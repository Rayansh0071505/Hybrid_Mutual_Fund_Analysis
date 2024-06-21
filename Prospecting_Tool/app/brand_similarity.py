from pymongo import MongoClient
import os
import numpy as np
from dotenv import load_dotenv
from bson import ObjectId
import openai
import time
from sklearn.metrics.pairwise import cosine_similarity
import tiktoken

load_dotenv()

mongo_url = os.getenv("MONGO_DB_URL")
client = MongoClient(mongo_url)
db = client["moe_prospecting_tool"]
creator_collection = db['creators_exp']
brand_collection = db['brand']
api_key = os.getenv("OPENAI_API_KEY")

def process_brand_creator_similarity(brand_id, creator_id, influencer_name):
    try:
        brand = brand_collection.find_one({"_id": ObjectId(brand_id)})
        creator = creator_collection.find_one({"_id": ObjectId(creator_id)})
        if not creator or not brand:
            print("Creator or brand not found in the database.")
            return (0, 0)

        influencer_data = next((item for item in brand.get('ideal_influencers', []) if item['account_name'] == influencer_name), None)
        if not influencer_data or 'save_influencer_caption_embedding' not in influencer_data:
            print("Influencer data not complete.")
            return (0, 0)

        influencer_embedding = influencer_data['save_influencer_caption_embedding']
        brand_context_embedding = np.array(brand['description_brand_goals'])

        if 'total_captions' in creator:
            creator_captions_embedding = embed_with_token_limit(creator['total_captions'], "text-embedding-3-large")
            # print("creator_captions_embedding",creator_captions_embedding[:5])
            description_similarities = calculate_similarity([brand_context_embedding], [creator_captions_embedding])
            influencer_similarities = calculate_similarity([influencer_embedding], [creator_captions_embedding])
            return (influencer_similarities, description_similarities)
        else:
            print("No caption data available.")
            return (0, 0)
    except Exception as e:
        print(f"Error processing similarity: {e}")
        return (0, 0)

def split_text_by_tokens(text, max_tokens, encoding_name="cl100k_base"):
    enc = tiktoken.get_encoding(encoding_name)
    tokens = enc.encode(text)
    text_chunks = []
    start = 0
    
    while start < len(tokens):
        end = min(start + max_tokens, len(tokens))
        chunk_tokens = tokens[start:end]
        chunk_text = enc.decode(chunk_tokens)
        text_chunks.append(chunk_text)
        start = end
    
    return text_chunks


def embed_with_token_limit(text, model, max_tokens=8000):
    text_chunks = split_text_by_tokens(text, max_tokens)
    embeddings = []
    for chunk in text_chunks:
        response = openai.Embedding.create(input=chunk, model=model)
        embeddings.append(response['data'][0]['embedding'])
    return np.mean(embeddings, axis=0)  # Average the embeddings



def calculate_similarity(embedding1, embedding2):
    if embedding1 is not None and embedding2 is not None:
        # Reshape embeddings to 2D arrays if they are 1D
        embedding1 = np.array(embedding1).reshape(1, -1)
        embedding2 = np.array(embedding2).reshape(1, -1)
        return cosine_similarity(embedding1, embedding2)[0][0]
    else:
        return None  # Return None if any embedding is None

def update_brand_similarity(creator_id, brand_id, brand_name, similarity):
    result = creator_collection.update_one(
        {'_id': ObjectId(creator_id), 'brand_goal_&_description_similarities.brand_id': {'$ne': brand_id}},
        {'$push': {'brand_goal_&_description_similarities': {
            'brand_id': brand_id,
            'brand_name': brand_name,
            'similarity': similarity
        }}}
    )
    if result.modified_count == 0:
        print("No update was made as the entry already exists.")
