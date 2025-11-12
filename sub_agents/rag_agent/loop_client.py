import asyncio
import json

from typing import Any
from uuid import uuid4

import httpx

from a2a.client import A2ACardResolver
from a2a.types import Message, TextPart


def print_welcome_message() -> None:
    print('Welcome to the RAG Agent console!')
    print('Ask questions to retrieve information from your knowledge base.')
    print("Type 'exit' to quit, or 'debug' to toggle debug mode (see raw responses):")


def get_user_query() -> str:
    return input('\n> ')


async def send_message_streaming_json(
    base_url: str, httpx_client: httpx.AsyncClient, message_text: str, debug: bool = False
) -> None:
    """Send message using JSON streaming endpoint."""
    message_id = uuid4().hex
    request_id = uuid4().hex
    
    message = Message(
        role='user',
        parts=[TextPart(text=message_text)],
        message_id=message_id,
    )
    
    # Try both payload formats - REST API might expect params directly or wrapped
    payload_formats = [
        # Format 1: Direct params (as MessageSendParams)
        {
            'message': {
                'role': message.role,
                'parts': [
                    {'type': 'text', 'text': part.text}
                    for part in message.parts
                    if hasattr(part, 'text')
                ],
                'messageId': message.message_id,
            }
        },
        # Format 2: Wrapped with id and params
        {
            'id': request_id,
            'params': {
                'message': {
                    'role': message.role,
                    'parts': [
                        {'type': 'text', 'text': part.text}
                        for part in message.parts
                        if hasattr(part, 'text')
                    ],
                    'messageId': message.message_id,
                }
            }
        },
    ]
    
    # Use the correct JSON streaming endpoint from A2A REST API
    # The actual endpoint is /v1/message:stream (not messages:sendStreaming)
    endpoints = [
        f'{base_url}/v1/message:stream',  # Correct A2A REST endpoint
        f'{base_url}/v1/message/stream',  # Alternative without colon
    ]
    
    # Try endpoints and payload formats
    last_error = None
    for url in endpoints:
        for payload in payload_formats:
            try:
                async with httpx_client.stream(
                    'POST',
                    url,
                    json=payload,
                    headers={'Content-Type': 'application/json', 'Accept': 'application/json'},
                    timeout=60.0,
                ) as response:
                    if response.status_code == 404:
                        # Try next endpoint
                        break  # Break out of payload loop to try next URL
                    if response.status_code == 400 or response.status_code == 422:
                        # Bad request - try next payload format
                        continue  # Continue to next payload for same URL
                        
                    response.raise_for_status()
                    
                    print('\nResponse: ', end='', flush=True)
                    
                    # Handle JSON streaming - could be newline-delimited JSON or SSE format
                    buffer = ''
                    has_output = False
                    async for chunk in response.aiter_bytes():
                        buffer += chunk.decode('utf-8', errors='ignore')
                        
                        # Process complete lines
                        while '\n' in buffer:
                            line, buffer = buffer.split('\n', 1)
                            line = line.strip()
                            if not line:
                                continue
                            
                            # Handle SSE format (data: prefix)
                            if line.startswith('data: '):
                                line = line[6:]
                            elif line.startswith('data:'):
                                line = line[5:]
                            
                            try:
                                data = json.loads(line)
                                # Debug: print raw data structure
                                if debug:
                                    print(f"\n[DEBUG] Received: {json.dumps(data, indent=2)}\n", flush=True)
                                
                                # Try different response structures
                                text_content = None
                                
                                # Structure 1: data['result']['artifact']['parts'][0]['text']
                                if 'result' in data and 'artifact' in data['result']:
                                    artifact = data['result']['artifact']
                                    if 'parts' in artifact:
                                        for part in artifact['parts']:
                                            if isinstance(part, dict):
                                                if 'text' in part:
                                                    text_content = part['text']
                                                elif 'root' in part and 'text' in part['root']:
                                                    text_content = part['root']['text']
                                            elif hasattr(part, 'text'):
                                                text_content = part.text
                                
                                # Structure 2: data['result']['artifact']['text']
                                if not text_content and 'result' in data and 'artifact' in data['result']:
                                    artifact = data['result']['artifact']
                                    if 'text' in artifact:
                                        text_content = artifact['text']
                                
                                # Structure 3: data['artifact']['parts'][0]['text']
                                if not text_content and 'artifact' in data:
                                    artifact = data['artifact']
                                    if 'parts' in artifact:
                                        for part in artifact['parts']:
                                            if isinstance(part, dict) and 'text' in part:
                                                text_content = part['text']
                                
                                # Structure 4: Direct text in result
                                if not text_content and 'result' in data:
                                    result = data['result']
                                    if isinstance(result, str):
                                        text_content = result
                                    elif isinstance(result, dict) and 'text' in result:
                                        text_content = result['text']
                                
                                if text_content:
                                    print(text_content, end='', flush=True)
                                    has_output = True
                                    
                            except json.JSONDecodeError as e:
                                # If it's not JSON, try to print it as plain text
                                if line and not line.startswith('{'):
                                    print(line, end='', flush=True)
                                    has_output = True
                                continue
                    
                    # Process any remaining buffer
                    if buffer.strip():
                        try:
                            data = json.loads(buffer.strip())
                            # Same extraction logic as above
                            if 'result' in data and 'artifact' in data['result']:
                                artifact = data['result']['artifact']
                                if 'parts' in artifact:
                                    for part in artifact['parts']:
                                        if isinstance(part, dict) and 'text' in part:
                                            print(part['text'], end='', flush=True)
                                            has_output = True
                        except json.JSONDecodeError:
                            if buffer.strip():
                                print(buffer.strip(), end='', flush=True)
                                has_output = True
                    
                    if not has_output:
                        print('(No response received - check if MCP server is running)')
                            
                    print('\n')  # Add newline after response
                    return  # Success, exit function
                    
            except httpx.HTTPStatusError as e:
                if e.response.status_code == 404:
                    last_error = f'Endpoint not found: {url}'
                    break  # Break out of payload loop to try next URL
                last_error = f'HTTP Error {e.response.status_code}: {e.response.text}'
                continue  # Try next payload
            except httpx.RemoteProtocolError as e:
                # Server closed connection - likely an error on the server side
                last_error = f'Server error (connection closed prematurely): {e}\n\nThis usually means:\n- The MCP server is not running (check http://localhost:10100/sse)\n- The RAG agent encountered an initialization error\n- Check the server logs for more details'
                break  # Don't retry, this is a server issue
            except Exception as e:
                last_error = f'Error: {e}'
                continue  # Try next payload
    
    # If we get here, all endpoints failed
    print(f'\n{last_error}\n')


async def interact_with_server(base_url: str, httpx_client: httpx.AsyncClient) -> None:
    """Interact with the RAG agent server."""
    debug_mode = [False]  # Use list to allow modification in nested scope
    
    while True:
        user_input = get_user_query()
        if user_input.lower() == 'exit':
            print('Goodbye!')
            break
        if user_input.lower() == 'debug':
            debug_mode[0] = not debug_mode[0]
            print(f'Debug mode: {"ON" if debug_mode[0] else "OFF"}\n')
            continue

        await send_message_streaming_json(base_url, httpx_client, user_input, debug=debug_mode[0])


async def main() -> None:
    print_welcome_message()
    base_url = 'http://localhost:8011'  # RAG agent default port
    
    async with httpx.AsyncClient(timeout=60.0) as httpx_client:
        # Verify the server is running by fetching the agent card
        try:
            resolver = A2ACardResolver(
                httpx_client=httpx_client,
                base_url=base_url,
            )
            agent_card = await resolver.get_agent_card()
            print(f'\nConnected to: {agent_card.name}')
            print(f'Description: {agent_card.description}\n')
        except Exception as e:
            print(f'\nWarning: Could not fetch agent card: {e}')
            print('Continuing anyway...\n')
        
        await interact_with_server(base_url, httpx_client)


if __name__ == '__main__':
    asyncio.run(main())
