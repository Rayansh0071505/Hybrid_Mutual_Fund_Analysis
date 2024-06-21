from apify_client import ApifyClient
import os
from datetime import datetime
from pymongo import MongoClient
from bson import ObjectId
import time
from app.brand_similarity import process_brand_creator_similarity
from app.process_influencers import get_country_from_instagram, process_influencer_data
mongo_url = os.getenv("MONGO_DB_URL")
mongo_client = MongoClient(mongo_url)
db = mongo_client["moe_prospecting_tool"]
api_key = os.getenv('OPENAI_API_KEY')

brand_collection = db['brand']
apify_api_key = os.getenv('APIFY_API_KEY')
client = ApifyClient(apify_api_key)
creators_collection = db['creators_exp']



def related_account(brand_id):
    brand = brand_collection.find_one({"_id": ObjectId(brand_id)}, {'ideal_influencers': 1, "_id": 1, 'brand_gender': 1})
    if not brand or 'ideal_influencers' not in brand:
        print("Brand or ideal influencers not found.")
        return

    ideal_influencers = [influencer.get('account_name') for influencer in brand.get('ideal_influencers', []) if influencer.get('account_name')]
    brand_gender = brand.get('brand_gender', 'unknown')
    print('brand_gender', brand_gender)
    
    for account in ideal_influencers:
        print("Processing account:", account)
    
        run_input = {"usernames": [account]}
        try:
            run = client.actor("apify/instagram-profile-scraper").call(run_input=run_input)
            for item in client.dataset(run["defaultDatasetId"]).iterate_items():
                if item and 'relatedProfiles' in item:
                    usernames = [profile['username'] for profile in item['relatedProfiles']]
                    print(f"total_account for {account} is {len(usernames)}")
                    for user in usernames:
                        if get_country_from_instagram(user):
                            influencer_data = process_influencer_data(user, brand_gender)
                            if influencer_data is None:
                                print(f"No influencer data found for {user}. Skipping...")
                                continue
                            save_related_creators(influencer_data, str(brand['_id']), account)
                            creator = update_and_retrieve_creator(user)
                            if creator:
                                print(f'creator id is {creator["_id"]}')
                                print(f'brand id is {brand["_id"]}')
                                influencer_similarity, brand_description_similarity = process_brand_creator_similarity(brand['_id'], creator["_id"], account)
                                if influencer_similarity is not None:
                                    adjusted_similarity = influencer_similarity + 0.22
                                    print('adjusted_similarity',adjusted_similarity)
                                    creators_collection.update_one(
                                        {'_id': creator['_id'], 'brand_influencer_similarities.brand_id': {'$ne': ObjectId(brand['_id'])}},
                                        {'$addToSet': {'brand_influencer_similarities': {
                                            'brand_id': ObjectId(brand['_id']),
                                            'similarity': adjusted_similarity * 100
                                        }}}
                                    )
                                print("Similarity processed:", influencer_similarity)
                                if brand_description_similarity is not None:
                                    creators_collection.update_one(
                                        {'_id': creator['_id'], 'brand_description_similarity.brand_id': {'$ne': ObjectId(brand['_id'])}},
                                        {'$addToSet': {'brand_description_similarity': {
                                            'brand_id': str(brand['_id']),
                                            'similarity': brand_description_similarity * 100
                                        }}}
                                    )

                                    creators_collection.update_one(
                                        {'_id': creator['_id'], 'avg_similarity.brand_id': {'$ne': ObjectId(brand['_id'])}},
                                        {'$addToSet': {'avg_similarity': {
                                            'brand_id': str(brand['_id']),
                                            'similarity': ((brand_description_similarity + adjusted_similarity) / 2) * 100
                                        }}}
                                    )
                                time.sleep(10)
                            else:
                                print(f"No creator found after update for username: {user}")
        except Exception as e:
            print(f"Failed to fetch related creator for {account} due to: {e}")

def save_related_creators(influencer_data, brand_id, ideal_account):
    if 'creator_name' not in influencer_data or not influencer_data['creator_name']:
        print(f"Missing or invalid username for data related to {ideal_account} from {brand_id}.")
        return

    # Ensuring that the brand_id is converted to ObjectId
    try:
        brand_object_id = ObjectId(brand_id)
        brand_data = brand_collection.find_one({"_id": ObjectId(brand_id)})
    except:
        print(f"Invalid brand_id: {brand_id}")
        return

    influencer_data.update({
        "extracted_brand_id": brand_object_id,  # Storing as ObjectId
        "related_to_ideal_account": ideal_account,
        "timestamp": datetime.now(),
        "brand_name": brand_data['brand_name'],
        "extracted_from_which_brand": "Null",
        "username": influencer_data['creator_name']  # Ensure this field is explicitly set
    })

    # Check if the username already exists in the database
    if creators_collection.find_one({"username": influencer_data['creator_name']}):
        print(f"Username {influencer_data['creator_name']} already exists in the database. Skipping insertion.")
        return

    # Insert the document if the username does not exist
    result = creators_collection.insert_one(influencer_data)
    print(f"Document saved with _id: {result.inserted_id}")

def update_and_retrieve_creator(username):
    if not username:
        print("Invalid username provided for update.")
        return None

    update_result = creators_collection.update_one(
        {"username": username},
        {"$set": {"last_checked": datetime.now()}}
    )

    if update_result.modified_count > 0:
        print(f"Updated creator: {username}")
    else:
        print(f"No updates made for creator: {username}")

    return creators_collection.find_one({"username": username})


# related_account('6664c3b9cbc913eb04d85661')
