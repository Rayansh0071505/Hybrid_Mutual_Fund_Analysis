# from apify_client import ApifyClient
# import os
# from datetime import datetime
# from pymongo import MongoClient
# from process_influencers import get_country_from_instagram, process_influencer_data, z_score_normalization
# from ideal_influencer import related_account
# from brand_similarity import process_brand_creator_similarity
# from bson import ObjectId  

# mongo_url = os.getenv("MONGO_DB_URL")
# mongo_client = MongoClient(mongo_url)
# db = mongo_client["moe_prospecting_tool"]
# api_key = os.getenv('OPENAI_API_KEY')

# brand_collection = db['brand']
# apify_api_key = os.getenv('APIFY_API_KEY')
# client = ApifyClient(apify_api_key)
# creators_collection = db['creators_exp']

# def get_creator_names(brand_id):
#     """
#     Fetch all creator names associated with a given brand_id.
#     """
#     try:
#         brand_object_id = ObjectId(brand_id)
#     except:
#         return None
#     return creators_collection.find({'extracted_from_brand': brand_object_id}, {'creator_name': 1, '_id': 0})

# def ideal_related_account(brand_id):
#     """
#     Process related accounts based on the brand_id.
#     """
#     print("inside ideal_related_account")
#     creator_entries = get_creator_names(brand_id)
#     if creator_entries is None:
#         return

#     # Use count_documents to get the count of documents that match the query
#     count = creators_collection.count_documents({'extracted_from_brand': ObjectId(brand_id)})
#     if count == 0:
#         print(f"No creators found for brand ID: {brand_id}")
#         return

#     for entry in creator_entries:
#         creator_name = entry.get('creator_name')
#         if creator_name:
#             run_input = {"usernames": [creator_name]}
#             try:
#                 run = client.actor("apify/instagram-profile-scraper").call(run_input=run_input)
#                 dataset = client.dataset(run["defaultDatasetId"])
#                 for item in dataset.iterate_items():
#                     usernames = [profile['username'] for profile in item['relatedProfiles']]
#                     for username in usernames:
#                         process_new_creator(brand_id, username)
#             except Exception as e:
#                 print(f"Failed to process creator {creator_name} due to: {e}")
#         else:
#             print("Creator name missing in entry.")

# def process_new_creator(brand_id, input_account):
#     # print(f"Processing and saving new creator data for {creator_name} from brand ID: {str(brand_id)}")  # Convert ObjectId to str for safe logging
#     brand = brand_collection.find_one({"_id": ObjectId(brand_id)}, {'ideal_influencers': 1, "_id": 1})

#     if 'ideal_influencers' in brand and brand['ideal_influencers']:
#         first_account = brand['ideal_influencers'][0]['account_name']
#         print(f"Processing for first ideal influencer: {first_account}")

#         try:
#             if get_country_from_instagram(input_account):
#                 influencer_data = process_influencer_data(input_account)
#                 if influencer_data:
#                     save_related_creators(influencer_data, str(brand_id), first_account)  # Convert ObjectId to str here as well
#                     creator = update_and_retrieve_creator(input_account)
#                     if creator:
#                         print(f'Creator ID: {str(creator["_id"])}, Brand ID: {str(brand["_id"])}')  # Conversion to str
#                         influencer_similarity, brand_description_similarity = process_brand_creator_similarity(str(brand['_id']), str(creator["_id"]), first_account)
#                         if influencer_similarity is not None:
#                             adjusted_similarity = influencer_similarity + 0.1
#                             creators_collection.update_one(
#                                 {'_id': creator['_id'], 'brand_influencer_similarities.brand_id': {'$ne': str(brand['_id'])}},
#                                 {'$addToSet': {'brand_influencer_similarities': {
#                                     'brand_id': str(brand['_id']),
#                                     'similarity': adjusted_similarity
#                                 }}}
#                             )
#                         if brand_description_similarity is not None:
#                             creators_collection.update_one(
#                                 {'_id': creator['_id'], 'brand_description_similarity.brand_id': {'$ne': str(brand['_id'])}},
#                                 {'$addToSet': {'brand_description_similarity': {
#                                     'brand_id': str(brand['_id']),
#                                     'similarity': brand_description_similarity
#                                 }}}
#                             )
#         except Exception as e:
#             print(f"Failed to fetch related creator for {first_account} due to: {e}")




# def save_related_creators(influencer_data, brand_id, ideal_account):
#     if 'creator_name' not in influencer_data or not influencer_data['creator_name']:
#         print(f"Missing or invalid username for data related to {ideal_account} from {brand_id}.")
#         return

#     # Ensuring that the brand_id is converted to ObjectId
#     try:
#         brand_object_id = ObjectId(brand_id)
#     except:
#         print(f"Invalid brand_id: {brand_id}")
#         return

#     influencer_data.update({
#         "extracted_from_brand": brand_object_id,  # Storing as ObjectId
#         "related_to_ideal_account": ideal_account,
#         "timestamp": datetime.now(),
#         "username": influencer_data['creator_name']  # Ensure this field is explicitly set
#     })


#     # Check if the username already exists in the database
#     if creators_collection.find_one({"username": influencer_data['creator_name']}):
#         print(f"Username {influencer_data['creator_name']} already exists in the database. Skipping insertion.")
#         return

#     # Insert the document if the username does not exist
#     result = creators_collection.insert_one(influencer_data)
#     print(f"Document saved with _id: {result.inserted_id}")

# def update_and_retrieve_creator(username):
#     if not username:
#         print("Invalid username provided for update.")
#         return None

#     update_result = creators_collection.update_one(
#         {"username": username},
#         {"$set": {"last_checked": datetime.now()}}
#     )

#     if update_result.modified_count > 0:
#         print(f"Updated creator: {username}")
#     else:
#         print(f"No updates made for creator: {username}")
    
#     return creators_collection.find_one({"username": username})

# # Example usage
# # related_account('6664c3b9cbc913eb04d85661')
# ideal_related_account('6664c3b9cbc913eb04d85661')