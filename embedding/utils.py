from google import genai
from django.conf import settings
import hashlib
from embedding.models import SpreadsheetKnowledge

client = genai.Client(api_key=settings.GEMINI_API_KEY)






def get_gemini_embedding(text):

    print(f"\n--- [DEBUG] Starting Embedding Process ---")
    print(f"[DEBUG] Input Text: {text[:100]}...")

    if not text or not isinstance(text, str):
        print(f"[DEBUG] Error: Invalid input text.")
        return None

    try:
        response = client.models.embed_content(
            model='models/gemini-embedding-001', 
            contents=text,
            config={
                'output_dimensionality': 768
            }
        )

        embedding_values = response.embeddings[0].values
        print(f"[DEBUG] Success! Vector Length: {len(embedding_values)}")
        print(f"[DEBUG] First 5 values: {embedding_values[:5]}")
        print(f"--- [DEBUG] Embedding Process Finished ---\n")
        return embedding_values
    except Exception as e:
        print(f"Embedding API Error: {e}")
        return None
    



def sync_spreadsheet_to_knowledge(user, grid_data):
    # ১. হেডার তৈরি (Row 0)
    headers = {
        k.split('-')[1]: str(v).replace("*", "").strip() 
        for k, v in grid_data.items() if k.startswith('0-')
    }
    
    # ২. হেডারের একটি ইউনিক হ্যাশ তৈরি করুন
    # এতে হেডার বদলালে এই হ্যাশ বদলে যাবে
    header_string = "".join([f"{k}:{v}" for k, v in sorted(headers.items())])
    header_hash = hashlib.md5(header_string.encode()).hexdigest()

    # ৩. ডাটা রো অনুযায়ী সাজানো
    rows = {}
    for k, v in grid_data.items():
        if '-' not in k or k.startswith('0-'): continue
        r_idx, c_idx = k.split('-')
        if r_idx not in rows: rows[r_idx] = {}
        rows[r_idx][c_idx] = str(v).strip()

    updated_count = 0

    for r_idx, cols in rows.items():
        # ৪. হ্যাশ তৈরিতে এখন ডাটার সাথে Header Hash-ও যুক্ত করুন
        # এতে হেডার বদলালেই সব রো 'Changed' হিসেবে ডিটেক্ট হবে
        data_string = "".join([f"{c}:{v}" for c, v in sorted(cols.items())])
        combined_hash = hashlib.md5((data_string + header_hash).encode()).hexdigest()
        
        # ডাটাবেস চেক (আমরা এখন শুধু একটি হ্যাশ ফিল্ডে সব চেক করছি)
        obj, created = SpreadsheetKnowledge.objects.get_or_create(
            user=user, 
            row_id=f"row_{r_idx}", 
            defaults={'column_hashes': {}, 'content': ''}
        )

        # ৫. স্মার্ট চেক: কম্বাইন্ড হ্যাশ না মিললে আপডেট হবে
        # এখানে 'header_hash' কি-টি আমরা column_hashes ডিকশনারিতে সেভ করে রাখব
        current_db_hash = obj.column_hashes.get('combined_hash')

        if created or current_db_hash != combined_hash:
            print(f"[DEBUG] Row {r_idx} processing (Header or Data changed)...")
            
            row_text = ", ".join([f"{headers.get(c, f'col_{c}')}: {v}" for c, v in cols.items()])
            
            vector = get_gemini_embedding(row_text)
            if vector:
                obj.content = row_text
                # নতুন হ্যাশ সেভ করে রাখা
                obj.column_hashes = {'combined_hash': combined_hash}
                obj.embedding = vector
                obj.save()
                updated_count += 1
        else:
            print(f"[DEBUG] Row {r_idx} matches. Skipping.")

    return updated_count








# def prepare_headers(grid_data):
#     """
#     grid_data থেকে Row 0 এর কলাম নামগুলো একটি ডিকশনারি হিসেবে দেয়।
#     আউটপুট উদাহরণ: {"0": "Product", "1": "Model", "2": "Price"}
#     """
#     headers = {}
#     for key, value in grid_data.items():
#         if key.startswith('0-'):  # শুধু প্রথম রো (Row 0) চেক করবে
#             parts = key.split('-')
#             if len(parts) == 2:
#                 col_idx = parts[1]
#                 # কলামের নাম থেকে স্টার (*) এবং অপ্রয়োজনীয় স্পেস বাদ দিবে
#                 headers[col_idx] = str(value).replace("*", "").strip()
#     return headers





# def smart_row_update(user, grid_data):
#     #<!--------------- header create ----------------!>
#     headers = {
#         k.split('-')[1]: str(v).replace("*", "").strip() 
#         for k, v in grid_data.items() if k.startswith('0-')
#     }

#     rows = {}
#     for k, v in grid_data.items():
#         if '-' not in k or k.startswith('0-'): continue
#         r_idx, c_idx = k.split('-')
#         if r_idx not in rows: rows[r_idx] = {}
#         rows[r_idx][c_idx] = str(v).strip()

#     updated_count = 0

#     for r_idx, cols in rows.items():
#         # প্রতিটি কলামের ভ্যালু দিয়ে একটি ইউনিক হ্যাস তৈরি
#         new_col_hashes = {c: hashlib.md5(val.encode()).hexdigest() for c, val in cols.items()}
        
#         # ডাটাবেস চেক
#         obj, created = SpreadsheetKnowledge.objects.get_or_create(
#             user=user, 
#             row_id=f"row_{r_idx}", 
#             defaults={'column_hashes': {}, 'content': ''}
#         )

#         if created or obj.column_hashes != new_col_hashes:
#             print(f"[DEBUG] Row {r_idx} changed or new. Updating...")
            
#             # বাক্য তৈরি: "Product: nokia, Price: 4444"
#             row_text = ", ".join([f"{headers.get(c, 'Field_'+c)}: {v}" for c, v in cols.items()])
            
#             # Gemini এমবেডিং
#             vector = get_gemini_embedding(row_text)
#             if vector:
#                 obj.content = row_text
#                 obj.column_hashes = new_col_hashes
#                 obj.embedding = vector
#                 obj.save()
#                 updated_count += 1
#         else:
#             print(f"[DEBUG] Row {r_idx} matches existing data. Skipping Gemini.")

#     return updated_count

    


















