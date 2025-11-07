"""Streamlit app for multi-agent orchestrator system."""

import asyncio
import base64
import os
from io import BytesIO

import httpx
import streamlit as st
from a2a.client import A2ACardResolver, A2AClient
from a2a.types import Message, MessageSendParams, SendStreamingMessageRequest, TextPart
from PIL import Image

# Page configuration
st.set_page_config(
    page_title='Multi-Agent Orchestrator',
    page_icon='🤖',
    layout='wide',
)

# Initialize session state
if 'messages' not in st.session_state:
    st.session_state.messages = []
if 'orchestrator_url' not in st.session_state:
    st.session_state.orchestrator_url = ''
if 'orchestrator_client' not in st.session_state:
    st.session_state.orchestrator_client = None
if 'connected' not in st.session_state:
    st.session_state.connected = False


async def connect_to_orchestrator(url: str):
    """Connect to orchestrator agent via A2A."""
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            card_resolver = A2ACardResolver(client, url)
            card = await card_resolver.get_agent_card()
            a2a_client = A2AClient(client, agent_card=card)
            return a2a_client, card
    except Exception as e:
        st.error(f'Failed to connect to orchestrator: {e}')
        return None, None


async def send_message_streaming(
    client: A2AClient, message_text: str, uploaded_image: bytes | None = None
):
    """Send message to orchestrator and stream response."""
    import uuid

    parts = [TextPart(text=message_text)]
    
    # Add image if provided
    if uploaded_image:
        from a2a.types import FilePart, FileWithBytes
        # FileWithBytes expects base64-encoded string, not raw bytes
        import base64
        image_base64 = base64.b64encode(uploaded_image).decode('utf-8')
        parts.append(
            FilePart(
                file=FileWithBytes(
                    bytes=image_base64,
                    mime_type='image/jpeg',
                    name='uploaded_image.jpg',
                )
            )
        )

    message = Message(
        role='user',
        parts=parts,
        message_id=str(uuid.uuid4()),
    )
    
    payload = MessageSendParams(id=str(uuid.uuid4()), message=message)
    request = SendStreamingMessageRequest(id=str(uuid.uuid4()), params=payload)
    
    async for event in client.send_message_streaming(request):
        yield event


def main():
    """Main Streamlit app."""
    st.title('🤖 Multi-Agent Orchestrator System')
    st.markdown(
        'Ask questions, upload images, and interact with the orchestrator agent system.'
    )

    # Sidebar for orchestrator connection
    with st.sidebar:
        st.header('⚙️ Orchestrator Connection')
        orchestrator_url = st.text_input(
            'Orchestrator Agent URL',
            value=st.session_state.orchestrator_url,
            placeholder='http://localhost:8001/',
            help='Enter the URL of the orchestrator agent',
        )

        if st.button('Connect', type='primary'):
            if orchestrator_url:
                with st.spinner('Connecting to orchestrator...'):
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    client, card = loop.run_until_complete(
                        connect_to_orchestrator(orchestrator_url)
                    )
                    if client and card:
                        st.session_state.orchestrator_client = client
                        st.session_state.orchestrator_url = orchestrator_url
                        st.session_state.connected = True
                        st.success(f'Connected to: {card.name}')
                        st.info(f'Description: {card.description}')
                    else:
                        st.session_state.connected = False
                    loop.close()
            else:
                st.warning('Please enter an orchestrator URL')

        if st.session_state.connected:
            st.success('✅ Connected')
            if st.button('Disconnect'):
                st.session_state.connected = False
                st.session_state.orchestrator_client = None
                st.rerun()
        else:
            st.warning('❌ Not Connected')

    # Main content area
    col1, col2 = st.columns([2, 1])

    with col1:
        # Chat interface
        st.header('💬 Chat')
        
        # Display chat history
        for message in st.session_state.messages:
            with st.chat_message(message['role']):
                if message.get('image'):
                    st.image(message['image'], caption='Uploaded Image')
                st.write(message['content'])

        # Image upload
        uploaded_file = st.file_uploader(
            'Upload Image (optional)', type=['png', 'jpg', 'jpeg']
        )
        uploaded_image_bytes = None
        if uploaded_file:
            image = Image.open(uploaded_file)
            st.image(image, caption='Uploaded Image', width=300)
            # Convert to bytes
            buffer = BytesIO()
            image.save(buffer, format='JPEG')
            uploaded_image_bytes = buffer.getvalue()

        # User input
        user_input = st.chat_input('Type your message here...')

        if user_input:
            if not st.session_state.connected:
                st.warning('Please connect to orchestrator first!')
            else:
                # Add user message to history
                message_data = {'role': 'user', 'content': user_input}
                if uploaded_image_bytes:
                    message_data['image'] = uploaded_file
                st.session_state.messages.append(message_data)

                # Display user message
                with st.chat_message('user'):
                    if uploaded_image_bytes:
                        st.image(uploaded_file, caption='Uploaded Image')
                    st.write(user_input)

                # Get response from orchestrator
                with st.chat_message('assistant'):
                    response_placeholder = st.empty()
                    full_response = ''

                    async def process_streaming_response():
                        """Process streaming response events."""
                        events = []
                        async for event in send_message_streaming(
                            st.session_state.orchestrator_client,
                            user_input,
                            uploaded_image_bytes,
                        ):
                            events.append(event)
                        return events

                    try:
                        loop = asyncio.new_event_loop()
                        asyncio.set_event_loop(loop)
                        
                        # Collect all events from the async generator
                        events = loop.run_until_complete(process_streaming_response())
                        
                        # Process events synchronously to update UI
                        for event in events:
                            # Handle different event types
                            if hasattr(event, 'root'):
                                if hasattr(event.root, 'result'):
                                    result = event.root.result
                                    if hasattr(result, 'parts'):
                                        for part in result.parts:
                                            if hasattr(part, 'text') and part.text:
                                                full_response += part.text
                                                response_placeholder.write(full_response)
                                            elif hasattr(part, 'file'):
                                                # Handle file artifacts (e.g., generated images)
                                                file_data = part.file
                                                if hasattr(file_data, 'bytes'):
                                                    st.image(
                                                        BytesIO(file_data.bytes),
                                                        caption='Generated Image',
                                                    )
                                elif hasattr(event.root, 'params'):
                                    # Handle task updates
                                    params = event.root.params
                                    if hasattr(params, 'message') and hasattr(params.message, 'parts'):
                                        for part in params.message.parts:
                                            if hasattr(part, 'text') and part.text:
                                                full_response += part.text
                                                response_placeholder.write(full_response)
                        
                        loop.close()
                        
                        # Add assistant response to history
                        st.session_state.messages.append({
                            'role': 'assistant',
                            'content': full_response,
                        })
                    except Exception as e:
                        st.error(f'Error: {e}')
                        try:
                            loop.close()
                        except:
                            pass

    with col2:
        st.header('📋 System Info')
        if st.session_state.connected:
            st.success('Orchestrator: Connected')
            st.info(f'URL: {st.session_state.orchestrator_url}')
        else:
            st.warning('Orchestrator: Not Connected')
        
        st.markdown('---')
        st.markdown('### Agent Architecture')
        st.markdown(
            '''
            **Orchestrator Agent**
            - Routes to Text or Image agents
            
            **Text Master Agent**
            - RAG Agent (MCP tools)
            - SQL Agent (MCP tools)
            - Web Search Agent (MCP tools)
            
            **Image Master Agent**
            - Classification Agent
            - Object Detection Agent
            - Caption Agent
            '''
        )


if __name__ == '__main__':
    main()

