from celery import shared_task
import requests
import json
from aiAgent.models import AgentAI
from rest_framework.response import Response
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
from webhooks.constants import TARGET_KEYWORDS
from aiAgent.data_processor import processor_spreadsheet_data
import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt




@shared_task
def process_ai_reply_task(data):
    sender_id = data.get('sender_id')
    page_id = data.get('page_id')
    request_type = data.get('type')
    text = data.get('comment_text') if request_type == 'facebook_comment' else data.get('message')

    if not all([sender_id, text, page_id]):
        print(f"Aborting: Missing core data in task. sender: {sender_id}, text: {text}")
        return

    
    try:
        agent_config = AgentAI.objects.get(page_id=page_id, is_active=True)
    
    except Exception as e:
        print(f'Error: Agent not found for page_id {page_id} - {e}')
        return

    

     # Keyword-based spreadsheet filtering logic
    sheet_context = ""
    extra_instruction = ""
    is_keyword_matched = False
    rows_dict = {}

    from datasheet.models import Spreadsheet
    sheet = Spreadsheet.objects.filter(user=agent_config.user).first()
    if sheet and sheet.data:
        all_grid_data = sheet.data.get('data', sheet.data)
        # Splitting messages into lowercase words
        user_words = set(text.lower().split())
        # clean grid data


        rows_dict, all_values_for_matching = processor_spreadsheet_data(all_grid_data, text)


        # Create an auto-keyword list from all values ​​in the spreadsheet (Product names, models, etc.)
        # If any words in the message match the data in the spreadsheet
        if user_words.intersection(all_values_for_matching):
            is_keyword_matched = True
            print(f">>> Auto-Matched Product/Model from Sheet!")

    # If auto-matching does not work, then check manual keywords (e.g. price, offer, location)
    if not is_keyword_matched and agent_config.custom_keywords:
        manual_keywords = [k.strip().lower() for k in agent_config.custom_keywords.split(',')]
        if any(word in text.lower() for word in manual_keywords):
            is_keyword_matched = True

    # Only if a match is found, the data will be added to the prompt.
    if is_keyword_matched:
        matched_content = []
        for r_idx, values in rows_dict.items():
            row_text = ' '.join(values).lower()
            if any(word in row_text for word in user_words):
                matched_content.append(" | ".join(values))

        if not matched_content:
            matched_content = [" | ".join(rows_dict[r]) for r in list(rows_dict.keys())[:5]]

                        
        clean_data = "\n".join(matched_content[:7])

        sheet_context = f"\n[DATA]:\n{clean_data}"
        extra_instruction = "Use [DATA] else follow system prompt."

              
    else:
        has_target_word = any(word in text.lower() for word in TARGET_KEYWORDS)

        
        if has_target_word or len(text) > 15:
            MissingRequirement.objects.create(ai_agent=agent_config, question=text, 
                sender_id=sender_id)
            print(f">>> Tracked: {text}")
    
        extra_instruction = " Be honest. If data not found, ask user to wait or check our catalog."

    page_access_token = agent_config.access_token
    # save user message
    # conditional memory loading
    memory_context = ""
    memory_triggers = ['আমার', 'নাম', 'অর্ডার', 'আগের', 'my', 'name', 'order', 'status']
    if any(word in text.lower() for word in memory_triggers):
        mem_data =  get_memory_context(agent_config, sender_id)
        if mem_data:
            memory_context = f"\nMem: {mem_data}"
            print(f">>> Memory Loaded for Sender: {sender_id}")


    save_message(agent_config, sender_id, text, 'user')

    # get memory context

    prompt_parts = [agent_config.system_prompt + extra_instruction]
    if sheet_context:
        prompt_parts.append(sheet_context)
    if memory_context:
        prompt_parts.append(memory_context)
    full_prompt = "\n".join(prompt_parts)
    # get history
    history = get_last_message(agent_config, sender_id, limit=3)

    try:
        # AI reply
        model_choice = agent_config.ai_model.lower()

        if 'gpt' in model_choice:
            print("DEBUG FULL PROMPT:", full_prompt)
            ai_response = generate_openai_reply(full_prompt, history, agent_config=agent_config)
        else:
            ai_response = generate_reply(full_prompt, history, agent_config=agent_config)

        # # ১. রেজাল্ট চেক করা (Unpack Error থেকে বাঁচার জন্য)
        if isinstance(ai_response, tuple) and len(ai_response) == 2:
            reply, tokens = ai_response
        else:
            reply = "Please try again"
            tokens = 0
            print(f">>> API Error: Falling back to default message.")

        # save AI message
        save_message(agent_config, sender_id, reply, 'assistant', tokens=tokens)
    except Exception as e:
        print(f"AI Generation Error: {e}")
        reply = "I'm having some technical issues. Please wait a moment."
        tokens = 0
        
    print(f' Reply : {reply} | Tokens Used : {tokens}')
    print(sender_id)

    print(">>> Calling Extractor Now!")
    try:
        handle_smart_memory_update(agent_config, sender_id, text)

    except Exception as e:
        print(f"Memory Handler Error: {e}")



    # n8n response webhook url
    N8N_RESPONSE_WEBHOOK = "https://n8n.srv1106977.hstgr.cloud/webhook/acba4d27-6e32-4145-8a82-b3e67dbff028"
    payload = {
        "sender_id": data.get('sender_id'),
        'reply': reply,
        'page_id': page_id,
        'page_access_token': page_access_token,
        'type': data.get('type'),
        'comment_id': data.get('comment_id'),
        'post_id': data.get('post_id')
    }

    try:
        response = requests.post(N8N_RESPONSE_WEBHOOK, json=payload, timeout=10)
        print(f"Reply sent to n8n for {sender_id}")
        response.raise_for_status()
        print("Successfully sent reply back to n8n")

    except Exception as e:
        print(f'Failed to send reply to n8n: {e}')
