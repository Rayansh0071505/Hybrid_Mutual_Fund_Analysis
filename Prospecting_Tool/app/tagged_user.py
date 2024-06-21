import logging
from pymongo import MongoClient
import os
from dotenv import load_dotenv
from datetime import datetime
from bson import ObjectId
from apify_client import ApifyClient
from app.process_influencers import process_influencer_data,get_country_from_instagram
import time
from app.brand_similarity import process_brand_creator_similarity
load_dotenv()
 
mongo_url = os.getenv("MONGO_DB_URL")
mongo_client = MongoClient(mongo_url)
db = mongo_client["moe_prospecting_tool"]

brand_collection = db['brand']
apify_api_key = os.getenv('APIFY_API_KEY')
client = ApifyClient(apify_api_key)

creator_collection = db['creators_exp']
brand_collection = db['brand']


# def get_tagged_user(brand):
#     """
#     Use scraper to get the tagged user of brand
#     """
#     # logging.basicConfig(level=logging.INFO)
    
    
#     run_input = {
#         "username": [brand],
#         "resultsLimit": 200,
#     }
#     run = client.actor("apify/instagram-tagged-scraper").call(run_input=run_input)
#     unique_usernames = set()

#     # try:
#     for item in client.dataset(run["defaultDatasetId"]).iterate_items():
#             owner_username = item.get('ownerUsername')
#             if owner_username:
#                 unique_usernames.add(owner_username)
    
#     # except Exception as e:
#     #     logging.error(f"An error occurred: {e}")
    
#     return unique_usernames


# def process_tagged_user_influencer(brand_id):
#     print('inside process_tagged_user_influencer')
#     """
#     Here we are checking for tagged user scraped from brand IG
#     """
#     try:
#         brand_data = brand_collection.find_one({"_id": ObjectId(brand_id)})
#         brand_instagram = brand_data['instagram']
#         if 'ideal_influencers' in brand_data and brand_data['ideal_influencers']:
#             first_account = brand_data['ideal_influencers'][0]['account_name']
        
#         brand_gender = brand_data.get('brand_gender','unknown')
#         tagged_influencers = get_tagged_user(brand_instagram)
#         print(f'Total num of tagged influencer based on user influener are {len(tagged_influencers)}')

#         for user in tagged_influencers:
#             if get_country_from_instagram(user):
#                 influencer_data = process_influencer_data(user,brand_id,brand_gender)
#                 if influencer_data:
#                     save_tagged_creators(influencer_data,brand_id,brand_instagram,first_account)
#                     creator = update_and_retrieve_creator(user)
#                     if creator:
#                         print(f'creator id is {creator["_id"]}')
#                         print(f'brand id is {brand_data["_id"]}')
#                         influencer_similarity, brand_description_similarity = process_brand_creator_similarity(brand_data['_id'], creator["_id"], first_account)
#                         if influencer_similarity is not None:
#                                         # adjusted_similarity = influencer_similarity + 0.1
#                                         creator_collection.update_one(
#                                             {'_id': creator['_id'], 'brand_influencer_similarities.brand_id': {'$ne': ObjectId(brand_data['_id'])}},
#                                             {'$addToSet': {'brand_influencer_similarities': {
#                                                 'brand_id': ObjectId(brand_data['_id']),
#                                                 'similarity': influencer_similarity
#                                             }}}
#                                         )
#                         print("Similarity processed:", influencer_similarity)
#                         if brand_description_similarity is not None:
#                                         # adjusted_similarity = brand_description_similarity + 0.1
#                                         creator_collection.update_one(
#                                             {'_id': creator['_id'], 'brand_description_similarity.brand_id': {'$ne': ObjectId(brand_data['_id'])}},
#                                             {'$addToSet': {'brand_description_similarity': {
#                                                 'brand_id': ObjectId(brand_data['_id']),
#                                                 'similarity': brand_description_similarity
#                                             }}}
#                                         )
#                         else:
#                             print(f"No creator found after update for username: {user}")
#     except Exception as e:
#             print(f"Failed to fetch related creator for {brand_id} due to: {e}")

# def process_tag_competitor_account(brand_id):
#     print('inside process_tag_competitor_account')
     
#     """
#     Here we are processing the tag influencers from brand competitors
#     """
#     try:
#         brand_data = brand_collection.find_one({"_id": ObjectId(brand_id)})s
#         brand_instagram = brand_data['instagram']
#         brand_gender = brand_data.get('brand_gender','unknown')
#         if 'ideal_influencers' in brand_data and brand_data['ideal_influencers']:
#             first_account = brand_data['ideal_influencers'][0]['account_name']

#         for competitor_account in brand_data.get('brand_competitors', []):
#             # for account in competitor_account:
#                 print (competitor_account)
#                 tagged_influencers = get_tagged_user(competitor_account)
#                 print(f'Total num of tagged influencer based on user competitor are {len(tagged_influencers)}')
                
#                 for user in tagged_influencers:
#                     if get_country_from_instagram(user):
#                         influencer_data = process_influencer_data(user,brand_gender)
#                         if influencer_data:
#                             save_tagged_creators_competitors(influencer_data,brand_id,competitor_account,first_account)
#                             creator = update_and_retrieve_creator(user)
#                             if creator:
#                                 print(f'creator id is {creator["_id"]}')
#                                 print(f'brand id is {brand_data["_id"]}')
#                                 influencer_similarity, brand_description_similarity = process_brand_creator_similarity(brand_data['_id'], creator["_id"], first_account)
#                                 if influencer_similarity is not None:
#                                                 # adjusted_similarity = influencer_similarity + 0.1
#                                                 creator_collection.update_one(
#                                                     {'_id': creator['_id'], 'brand_influencer_similarities.brand_id': {'$ne': ObjectId(brand_data['_id'])}},
#                                                     {'$addToSet': {'brand_influencer_similarities': {
#                                                         'brand_id': ObjectId(brand_data['_id']),
#                                                         'similarity': influencer_similarity
#                                                     }}}
#                                                 )
#                                 print("Similarity processed:", influencer_similarity)
#                                 if brand_description_similarity is not None:
#                                                 # adjusted_similarity = brand_description_similarity + 0.1
#                                                 creator_collection.update_one(
#                                                     {'_id': creator['_id'], 'brand_description_similarity.brand_id': {'$ne': ObjectId(brand_data['_id'])}},
#                                                     {'$addToSet': {'brand_description_similarity': {
#                                                         'brand_id': ObjectId(brand_data['_id']),
#                                                         'similarity': brand_description_similarity
#                                                     }}}
#                                                 )
#                                 else:
#                                     print(f"No creator found after update for username: {user}")

#     except Exception as e:
#         print(f"Failed to fetch related creator for {brand_id} due to: {e}")


# def save_tagged_creators(influencer_data, brand_id,brand_instagram,ideal_influencer_compared):

#     """
#     Saving influencer data with brand_id and from which brand it is extracted
#     """


#     # Ensuring that the brand_id is converted to ObjectId
#     try:
#         brand_object_id = ObjectId(brand_id)
#         brand_data = brand_collection.find_one({"_id": ObjectId(brand_id)})
#     except:
#         print(f"Invalid brand_id: {brand_id}")
#         return

#     influencer_data.update({
#         "extracted_brand_id": brand_object_id,
#         "extracted_from_which_brand":brand_instagram,
#         "brand_name":brand_data['brand_name'],
#         "timestamp": datetime.now(),
#         "related_to_ideal_account":ideal_influencer_compared,
#         "username": influencer_data['creator_name']  # Ensure this field is explicitly set
#     })


#     # Check if the username already exists in the database
#     if creator_collection.find_one({"username": influencer_data['creator_name']}):
#         print(f"Username {influencer_data['creator_name']} already exists in the database. Skipping insertion.")
#         return

#     # Insert the document if the username does not exist
#     result = creator_collection.insert_one(influencer_data)
#     print(f"Document saved with _id: {result.inserted_id}")

# def save_tagged_creators_competitors(influencer_data, brand_id,competitor_account,ideal_influencer_compared):

#     """
#     Saving influencer data with brand_id and from which brand it is extracted
#     """


#     # Ensuring that the brand_id is converted to ObjectId
#     try:
#         brand_object_id = ObjectId(brand_id)
#         brand_data = brand_collection.find_one({"_id": ObjectId(brand_id)})
#     except:
#         print(f"Invalid brand_id: {brand_id}")
#         return

#     influencer_data.update({
#         "extracted_brand_id": brand_object_id,  
#         "brand_name":brand_data['brand_name'],
#         "timestamp": datetime.now(),
#         "username": influencer_data['creator_name'],  # Ensure this field is explicitly set
#         "extracted_from_which_brand" : competitor_account,
#         "related_to_ideal_account":ideal_influencer_compared
#     })


#     # Check if the username already exists in the database
#     if creator_collection.find_one({"username": influencer_data['creator_name']}):
#         print(f"Username {influencer_data['creator_name']} already exists in the database. Skipping insertion.")
#         return

#     # Insert the document if the username does not exist
#     result = creator_collection.insert_one(influencer_data)
#     print(f"Document saved with _id: {result.inserted_id}")


# def update_and_retrieve_creator(username):
#     if not username:
#         print("Invalid username provided for update.")
#         return None

#     update_result = creator_collection.update_one(
#         {"username": username},
#         {"$set": {"last_checked": datetime.now()}}
#     )

#     if update_result.modified_count > 0:
#         print(f"Updated creator: {username}")
#     else:
#         print(f"No updates made for creator: {username}")
    
#     return creator_collection.find_one({"username": username})



def get_tagged_user(brand):
    """
    Use scraper to get the tagged user of brand
    """
    # logging.basicConfig(level=logging.INFO)
    
    
    run_input = {
        "username": [brand],
        "resultsLimit": 200,
    }
    run = client.actor("apify/instagram-tagged-scraper").call(run_input=run_input)
    unique_usernames = set()

    # try:
    for item in client.dataset(run["defaultDatasetId"]).iterate_items():
            owner_username = item.get('ownerUsername')
            if owner_username:
                unique_usernames.add(owner_username)
    
    # except Exception as e:
    #     logging.error(f"An error occurred: {e}")
    
    return unique_usernames


def process_tagged_user_influencer(brand_id):
    print('inside process_tagged_user_influencer')
    """
    Here we are checking for tagged user scraped from brand IG
    """
    
    brand_data = brand_collection.find_one({"_id": ObjectId(brand_id)})
    brand_instagram = brand_data['instagram']
    if 'ideal_influencers' in brand_data and brand_data['ideal_influencers']:
            first_account = brand_data['ideal_influencers'][0]['account_name']
        
    brand_gender = brand_data.get('brand_gender','unknown')
    tagged_influencers = get_tagged_user(brand_instagram)
    print(f'Total num of tagged influencer based on user influener are {len(tagged_influencers)}')

    for user in tagged_influencers:
            if get_country_from_instagram(user):
                influencer_data = process_influencer_data(user,brand_gender)
                if influencer_data:
                    save_tagged_creators(influencer_data,brand_id,brand_instagram,first_account)
                    creator = update_and_retrieve_creator(user)
                    if creator:
                        print(f'creator id is {creator["_id"]}')
                        print(f'brand id is {brand_data["_id"]}')
                        influencer_similarity, brand_description_similarity = process_brand_creator_similarity(brand_data['_id'], creator["_id"], first_account)
                        if influencer_similarity is not None:
                                        # adjusted_similarity = influencer_similarity + 0.1
                                        creator_collection.update_one(
                                            {'_id': creator['_id'], 'brand_influencer_similarities.brand_id': {'$ne': ObjectId(brand_data['_id'])}},
                                            {'$addToSet': {'brand_influencer_similarities': {
                                                'brand_id': ObjectId(brand_data['_id']),
                                                'similarity': influencer_similarity
                                            }}}
                                        )
                        print("Similarity processed:", influencer_similarity)
                        if brand_description_similarity is not None:
                                        # adjusted_similarity = brand_description_similarity + 0.1
                                        creator_collection.update_one(
                                            {'_id': creator['_id'], 'brand_description_similarity.brand_id': {'$ne': ObjectId(brand_data['_id'])}},
                                            {'$addToSet': {'brand_description_similarity': {
                                                'brand_id': ObjectId(brand_data['_id']),
                                                'similarity': brand_description_similarity
                                            }}}
                                        )
                                        creator_collection.update_one(
                                        {'_id': creator['_id'], 'avg_similarity.brand_id': {'$ne': ObjectId(brand_data['_id'])}},
                                        {'$addToSet': {'avg_similarity': {
                                            'brand_id': str(brand_data['_id']),
                                            'similarity': ((brand_description_similarity + influencer_similarity) / 2) * 100
                                        }}})
                               
                        else:
                            print(f"No creator found after update for username: {user}")
                        time.sleep(10)     
    # except Exception as e:
    #         print(f"Failed to fetch related creator for {brand_id} due to: {e}")

def process_tag_competitor_account(brand_id):
    print('inside process_tag_competitor_account')
     
    """
    Here we are processing the tag influencers from brand competitors
    """
    # try:
    brand_data = brand_collection.find_one({"_id": ObjectId(brand_id)})
    brand_instagram = brand_data['instagram']
    brand_gender = brand_data.get('brand_gender','unknown')
    if 'ideal_influencers' in brand_data and brand_data['ideal_influencers']:
            first_account = brand_data['ideal_influencers'][0]['account_name']

    for competitor_account in brand_data.get('brand_competitors', []):
            # for account in competitor_account:
                print (competitor_account)
                tagged_influencers = get_tagged_user(competitor_account)
                print(f'Total num of tagged influencer based on user competitor are {len(tagged_influencers)}')
                
                for user in tagged_influencers:
                    if get_country_from_instagram(user):
                        influencer_data = process_influencer_data(user,brand_gender)
                        if influencer_data:
                            save_tagged_creators_competitors(influencer_data,brand_id,competitor_account,first_account)
                            creator = update_and_retrieve_creator(user)
                            time.sleep(10)
                            if creator:
                                print(f'creator id is {creator["_id"]}')
                                print(f'brand id is {brand_data["_id"]}')
                                influencer_similarity, brand_description_similarity = process_brand_creator_similarity(brand_data['_id'], creator["_id"], first_account)
                                if influencer_similarity is not None:
                                                if influencer_similarity>0:
                                                # adjusted_similarity = influencer_similarity + 0.1
                                                    creator_collection.update_one(
                                                        {'_id': creator['_id'], 'brand_influencer_similarities.brand_id': {'$ne': ObjectId(brand_data['_id'])}},
                                                        {'$addToSet': {'brand_influencer_similarities': {
                                                            'brand_id': ObjectId(brand_data['_id']),
                                                            'similarity': influencer_similarity
                                                        }}}
                                                    )
                                print("Similarity processed:", influencer_similarity)
                                if brand_description_similarity is not None:
                                                # adjusted_similarity = brand_description_similarity + 0.1
                                                if brand_description_similarity>0:
                                                    creator_collection.update_one(
                                                        {'_id': creator['_id'], 'brand_description_similarity.brand_id': {'$ne': ObjectId(brand_data['_id'])}},
                                                        {'$addToSet': {'brand_description_similarity': {
                                                            'brand_id': ObjectId(brand_data['_id']),
                                                            'similarity': brand_description_similarity
                                                        }}}
                                                    )
                                                    creator_collection.update_one(
                                            {'_id': creator['_id'], 'avg_similarity.brand_id': {'$ne': ObjectId(brand_data['_id'])}},
                                            {'$addToSet': {'avg_similarity': {
                                                'brand_id': str(brand_data['_id']),
                                                'similarity': ((brand_description_similarity + influencer_similarity) / 2) * 100
                                            }}}
                                        )
                                                else:
                                                    print(f"No creator found after update for username: {user}")
                                else:
                                      print("Similarity is 0 may be")
                                time.sleep(10)   

    # except Exception as e:
    #     print(f"Failed to fetch related creator for {brand_id} due to: {e}")


def save_tagged_creators(influencer_data, brand_id,brand_instagram,ideal_influencer_compared):

    """
    Saving influencer data with brand_id and from which brand it is extracted
    """


    # Ensuring that the brand_id is converted to ObjectId
    try:
        brand_object_id = ObjectId(brand_id)
        brand_data = brand_collection.find_one({"_id": ObjectId(brand_id)})
    except:
        print(f"Invalid brand_id: {brand_id}")
        return

    influencer_data.update({
        "extracted_brand_id": brand_object_id,
        "extracted_from_which_brand":brand_instagram,
        "brand_name":brand_data['brand_name'],
        "timestamp": datetime.now(),
        "related_to_ideal_account":ideal_influencer_compared,
        "username": influencer_data['creator_name']  # Ensure this field is explicitly set
    })


    # Check if the username already exists in the database
    if creator_collection.find_one({"username": influencer_data['creator_name']}):
        print(f"Username {influencer_data['creator_name']} already exists in the database. Skipping insertion.")
        return

    # Insert the document if the username does not exist
    result = creator_collection.insert_one(influencer_data)
    print(f"Document saved with _id: {result.inserted_id}")

def save_tagged_creators_competitors(influencer_data, brand_id,competitor_account,ideal_influencer_compared):

    """
    Saving influencer data with brand_id and from which brand it is extracted
    """


    # Ensuring that the brand_id is converted to ObjectId
    try:
        brand_object_id = ObjectId(brand_id)
        brand_data = brand_collection.find_one({"_id": ObjectId(brand_id)})
    except:
        print(f"Invalid brand_id: {brand_id}")
        return

    influencer_data.update({
        "extracted_brand_id": brand_object_id,  
        "brand_name":brand_data['brand_name'],
        "timestamp": datetime.now(),
        "username": influencer_data['creator_name'],  # Ensure this field is explicitly set
        "extracted_from_which_brand" : competitor_account,
        "related_to_ideal_account":ideal_influencer_compared
    })


    # Check if the username already exists in the database
    if creator_collection.find_one({"username": influencer_data['creator_name']}):
        print(f"Username {influencer_data['creator_name']} already exists in the database. Skipping insertion.")
        return

    # Insert the document if the username does not exist
    result = creator_collection.insert_one(influencer_data)
    print(f"Document saved with _id: {result.inserted_id}")


def update_and_retrieve_creator(username):
    if not username:
        print("Invalid username provided for update.")
        return None

    update_result = creator_collection.update_one(
        {"username": username},
        {"$set": {"last_checked": datetime.now()}}
    )

    if update_result.modified_count > 0:
        print(f"Updated creator: {username}")
    else:
        print(f"No updates made for creator: {username}")
    
    return creator_collection.find_one({"username": username})