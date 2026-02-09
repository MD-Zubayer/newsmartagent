# webhooks/views.py
from django.shortcuts import render
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny, IsAdminUser
from chat.services import save_message, get_last_message
from aiAgent.gemini import generate_reply
from aiAgent.openai import generate_openai_reply
from aiAgent.models import AgentAI, MissingRequirement
from aiAgent.utils import get_memory_context
from aiAgent.memory_service import extract_and_update_memory
from aiAgent.memory_handler import handle_smart_memory_update
import threading
from webhooks.constants import TARGET_KEYWORDS
from aiAgent.data_processor import processor_spreadsheet_data
import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from webhooks.tasks import process_ai_reply_task
# Create your views here.




@api_view(['POST', 'GET'])
@permission_classes([AllowAny])
def test_webhook(request):
    
    print('Incoming form n8n: ', request.data)

    return Response({'status': 'ok', 'message': 'django connected successfully'})





@api_view(['POST'])
@permission_classes([AllowAny])
def ai_webhook(request):
    data = request.data

    # first validation
    sender_id = data.get('sender_id')
    page_id = data.get('page_id')

    # comment or message

    request_type = data.get('type')
    text = data.get('comment_text') if request_type == 'facebook_comment' else data.get('message')

    if not all([sender_id, text, page_id]):
        print(f"Missing data: sender={sender_id}, text={text}, page={page_id}")
        return Response({'error': 'Missing data'}, status=400)

    
    # send to celery
    process_ai_reply_task.delay(data)

    return Response({
        'status': 'accepted',
        'message': 'Task is processing is background'
    }, status=202)