import asyncio

from typing import Any
from uuid import uuid4

import httpx

from a2a.client import A2ACardResolver, A2AClient
from a2a.types import (
    MessageSendParams,
    SendStreamingMessageRequest,
)


def print_welcome_message() -> None:
    print('Welcome to the generic A2A client!')
    print("Please enter your query (type 'exit' to quit):")


def get_user_query() -> str:
    return input('\n> ')


async def interact_with_server(client: A2AClient) -> None:
    while True:
        user_input = get_user_query()
        if user_input.lower() == 'exit':
            print('bye!~')
            break

        send_message_payload: dict[str, Any] = {
            'message': {
                'role': 'user',
                'parts': [{'type': 'text', 'text': user_input}],
                'messageId': uuid4().hex,
            },
        }

        try:
            streaming_request = SendStreamingMessageRequest(
                id=uuid4().hex,
                params=MessageSendParams(**send_message_payload)
            )
            stream_response = client.send_message_streaming(streaming_request)
            async for chunk in stream_response:
                print(get_response_text(chunk), end='', flush=True)
                await asyncio.sleep(0.1)
        except Exception as e:
            print(f'An error occurred: {e}')


def get_response_text(chunk):
    data = chunk.model_dump(mode='json', exclude_none=True)
    return data['result']['artifact']['parts'][0]['text']


async def main() -> None:
    print_welcome_message()
    base_url = 'http://localhost:10001'
    async with httpx.AsyncClient() as httpx_client:
        # Fetch the agent card using A2ACardResolver
        resolver = A2ACardResolver(
            httpx_client=httpx_client,
            base_url=base_url,
        )
        agent_card = await resolver.get_agent_card()
        
        # Create the A2AClient with the fetched agent card
        client = A2AClient(
            httpx_client=httpx_client, agent_card=agent_card
        )
        await interact_with_server(client)


if __name__ == '__main__':
    asyncio.run(main())
