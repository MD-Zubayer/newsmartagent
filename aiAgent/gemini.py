# aiAgent/gemini.py
from google import genai
from django.conf import settings
from aiAgent.utils import count_gemini_tokens



client = genai.Client(api_key=settings.GEMINI_API_KEY)



def generate_reply(system_promt, messages, agent_config):

    model_name = agent_config.ai_model if 'gemini' in agent_config.ai_model else 'models/gemini-2.5-flash'


    formatted_history = []
    for m in messages:
        # prompt += f'{m['role']}: {m['content']}\n'
        role = 'model' if m['role'] == 'assistant' else 'user'
        formatted_history.append({
            'role': role,
            'parts': [{'text': m['content']}]
        })
    
    try:
        response = client.models.generate_content(
            model=model_name,
            contents=formatted_history,
            config={
                'system_instruction': system_promt,
                'temperature': agent_config.temperature,
                'max_output_tokens': agent_config.max_tokens
            }
        )

        if response.text:
            reply = response.text.strip()
            try: 
                input_tokens = response.usage_metadata.prompt_token_count
                output_tokens = response.usage_metadata.candidates_token_count
                total_tokens = input_tokens + output_tokens
            except:
                output_tokens = 0
            
            total_tokens = input_tokens + output_tokens

            print(f"Gemini Input:  {input_tokens}")
            print(f"Gemini output: {output_tokens}")
            print(f"Gemini total_tokens: {total_tokens}")
            # return reply, total_tokens
            return {
                "reply": reply,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "total_tokens": total_tokens,
                "model_name": model_name,
                "status": "success"
            }
        else:
            # return "Sorry, I didn't understand.", 0
            return {
                "reply": "Sorry, I didn't understand.",
                "total_tokens": 0,
                "status": "empty"
            }
                  
    except Exception as e:

        print(f'Gemini API Error: {str(e)}')
        return {
            "reply": "The system is experiencing some problems, please try again later.",
            "total_tokens": 0,
            "status": "error",
            "error_message": str(e)
        }

            



