from pymongo import MongoClient
import os
from dotenv import load_dotenv
import openai
import time
from bson import ObjectId
from apify_client import ApifyClient
from app.brand_similarity import split_text_by_tokens,embed_with_token_limit

load_dotenv()

mongo_url = os.getenv("MONGO_DB_URL")
mongo_client = MongoClient(mongo_url)
db = mongo_client["moe_prospecting_tool"]
api_key = os.getenv('OPENAI_API_KEY')

brand_collection = db['brand']
apify_api_key = os.getenv('APIFY_API_KEY')

# Initialize the Apify client with the API key
client = ApifyClient(apify_api_key)


def get_brand_data(brand_id):
    try:
        brand = brand_collection.find_one({"_id": ObjectId(brand_id)})
        if not brand:
            print("Brand not found.")
            return []

        # brand_data_list = []
        get_ideal_influencer_caption(brand_id)  # Ensure this function works correctly
        brand = brand_collection.find_one({"_id": ObjectId(brand_id)})
        brand_data_list = []

        for influencer in brand.get('ideal_influencers', []):
            # print(f"Influencer data: {influencer}")  # This will show what data is actually being processed.
            account_name = influencer.get('account_name', 'Unknown account')
            captions = influencer.get('captions', "")
            # print(f"Account Name: {account_name}, Captions: {captions}")  # Check what is retrieved as captions

            if captions:  
                # Processing steps...
                # print(captions)
            

                try:
                    response = openai.Embedding.create(input=captions, model="text-embedding-3-large")
                    # Assuming response is a dictionary that includes a list of embeddings under keys 'data' and 'embedding'
                    if 'data' in response and len(response['data']) > 0:
                        embedding = response['data'][0].get('embedding')  
                        if embedding:
                            # print(embedding[:10])  # Make sure embedding is a list before slicing
                            brand_collection.update_one(
                                {'_id': ObjectId(brand_id), 'ideal_influencers.account_name': account_name},
                                {'$set': {'ideal_influencers.$.save_influencer_caption_embedding': embedding}}
                            )
                    else:
                        print("No embedding data found.")
                    time.sleep(5)
                except Exception as e:
                    print(f"Failed to process captions embedding for {account_name} due to: {e}")

            else:
                print(f"No captions available for {account_name}, skipping embedding generation.")

        # Check if description needs to be updated or generated
        if 'description' not in brand:
            description = generate_description(brand.get('website', 'No website provided'))
            brand_goals = brand.get('brand_goals', '')
            combined_text = description + ' ' + brand_goals

            try:
                response = openai.Embedding.create(input=combined_text, model="text-embedding-3-large")
                # response = embed_with_token_limit(input=combined_text, model="text-embedding-3-large")
                brand_description_embedding = response['data'][0]['embedding']
                brand_collection.update_one(
                    {'_id': ObjectId(brand_id)},
                    {'$set': {
                        'description': description,
                        'description_brand_goals': brand_description_embedding
                    }}
                )
                time.sleep(5)  # Sleep to avoid rate limits or overloading API calls
            except Exception as e:
                print(f"Failed to update brand description and embedding due to: {e}")
        else:
            description = brand['description']

        # Append brand data to list
        brand_data_list.append({
            "brand_name": brand['brand_name'],
            "brand_id": brand['_id'],
            "instagram": brand['instagram'],
            "description": description,
            "save_description_goal_embedding": brand.get('save_description_goal_embedding', None),
            "competitor_profile": brand.get('competitor_profile', []),
            "brand_goals": brand['brand_goals'],
            "ideal_influencers": brand.get('ideal_influencers', []),
            "tags": brand['tags']
        })

        return brand_data_list

    except Exception as e:
        print(f"An error occurred while fetching brand data: {e}")
        return []

def generate_description(website_url):
    openai.api_key = api_key

    prompt = f"Write a description about the company for Instagram influencer, what is company about and explain their product and service in detail, take input data for company from the website which is: {website_url}"
    messages = [{"role": "system", "content": "You are an assistant."},
                {"role": "user", "content": prompt}]

    try:
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo-0125",
            messages=messages,
            max_tokens=800,
            temperature=0.7
        )
        description = response.choices[0].message.content.strip()
        return description
    except Exception as e:
        return str(e)
    

def get_ideal_influencer_caption(brand_id):
    try:
        # Fetch the brand document from MongoDB
        brand = brand_collection.find_one({"_id": ObjectId(brand_id)}, {"ideal_influencers": 1})
        if not brand or 'ideal_influencers' not in brand:
            print("Brand or ideal influencers not found.")
            return

        # Process each influencer's Instagram account
        ideal_influencers = [influencer['account_name'] for influencer in brand['ideal_influencers']]
        for account in ideal_influencers:
            profile_input = {
                "directUrls": [f"https://www.instagram.com/{account}/"],
                "resultsType": "posts",
                "resultsLimit": 20  # Adjust the limit as needed
            }
            try:
                # Call Apify to scrape the data
                profile_run = client.actor("apify/instagram-scraper").call(run_input=profile_input)
                
                # Initialize a list to accumulate all captions
                all_captions = []

                # Iterate through all items/posts retrieved by the scraper
                for post in client.dataset(profile_run["defaultDatasetId"]).iterate_items():
                    if 'caption' in post:
                        all_captions.append(post['caption'])  # Append each caption to the list

                # Join all captions into a single string
                combined_captions = ' '.join(all_captions)

                # Update the MongoDB document with the combined captions
                brand_collection.update_one(
                    {'_id': ObjectId(brand_id), 'ideal_influencers.account_name': account},
                    {'$set': {'ideal_influencers.$.captions': combined_captions}}
                )

            except Exception as e:
                print(f"Failed to scrape data for {account} due to: {e}")

    except Exception as e:
        print(f"An error occurred while processing the brand: {e}")