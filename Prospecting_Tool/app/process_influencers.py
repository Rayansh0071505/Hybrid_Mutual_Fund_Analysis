from pymongo import MongoClient
import os
from dotenv import load_dotenv
from apify_client import ApifyClient
from datetime import datetime
import requests
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
import json
import os
import requests
import google.generativeai as genai
from tempfile import NamedTemporaryFile
import time

# Configure the Google AI API key
# Load environment variables
load_dotenv()

# API keys and database URLs
apify_api_key = os.getenv("APIFY_API_KEY")
mongo_url = os.getenv("MONGO_DB_URL")
rapid_api_key = os.getenv("RAPID_API_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
genai.configure(api_key=GEMINI_API_KEY)

# MongoDB setup
client_mongo = MongoClient(mongo_url)
db = client_mongo["moe_prospecting_tool"]
creator_collection = db['creators_exp']
brand_collection = db['brand']

# Apify client setup
client = ApifyClient(apify_api_key)

def download_image(url):
    response = requests.get(url)
    if response.status_code == 200:
        temp_file = NamedTemporaryFile(delete=False, suffix='.jpeg')
        with open(temp_file.name, 'wb') as f:
            f.write(response.content)
        return temp_file.name
    else:
        raise Exception(f"Failed to download image from {url}")

def upload_to_gemini(path):
    file = genai.upload_file(path, mime_type='image/jpeg')
    return file

def extract_gender_age(json_data):
    clean_json = json_data.replace('json', '').strip().strip('`')
    try:
        data = json.loads(clean_json)
        if isinstance(data, list) and len(data) > 0:
            data = data[0]
        gender = data.get('gender', 'unknown')
        age = data.get('age', 'unknown')
        return gender, age
    except json.JSONDecodeError as e:
        print("JSON Decode Error:", e)
        print("Cleaned Data Attempted to Decode:", clean_json)
        return 'unknown', 'unknown'
    except (TypeError, KeyError, AttributeError) as e:
        print("Error processing JSON data:", e)
        return 'unknown', 'unknown'

def retry_operation(request_func, max_attempts=3, delay=5):
    for attempt in range(max_attempts):
        try:
            result = request_func()  # Directly process the result as it is returned
            if result:  # Check for non-empty result instead of a Response object
                return result
            else:
                print(f"Attempt {attempt + 1}: Empty or invalid result")
        except Exception as e:
            print(f"Attempt {attempt + 1} failed with an exception: {e}")

        if attempt < max_attempts - 1:
            print(f"Waiting {delay} seconds before retrying...")
            time.sleep(delay)

    raise Exception("All retry attempts failed.")

def query_image_info(image_url):
    def process_image_info():
        local_path = download_image(image_url)
        uploaded_file = upload_to_gemini(local_path)
        generation_config = {"temperature": 1, "top_p": 0.95, "top_k": 64, "max_output_tokens": 8192, "response_mime_type": "text/plain"}
        model = genai.GenerativeModel(model_name="gemini-1.5-pro", generation_config=generation_config)
        chat_session = model.start_chat(history=[{"role": "user", "parts": [uploaded_file]}])
        response = chat_session.send_message("Determine the age and gender of the person in the image and give answer in json format in a single word: male or female and approx age (do not give the range) and if there is no person show null")
        time.sleep(3)
        clean_response = response.text.replace('json', '').strip().strip('`')
        # print("Cleaned Model response text:", clean_response)
        return clean_response
    
    return retry_operation(process_image_info)




def process_influencer_data(influencer_account,brand_gender):
    """
    Fetch influencer account details from Instagram and calculate engagement rate.
    If 'brand_gender' is 'both', return all data; if not, filter by gender.
    """
    profile_input = {
        "directUrls": [f"https://www.instagram.com/{influencer_account}/"],
        "resultsType": "details"
    }
    try:
        profile_run = client.actor("apify/instagram-scraper").call(run_input=profile_input)
        profile_item = next(client.dataset(profile_run["defaultDatasetId"]).iterate_items(), None)
    except Exception as e:
        print(f"Failed to scrape data for {influencer_account} due to: {e}")
        return None  # Early exit on failure

    if not profile_item:
        print(f"No data available for {influencer_account}")
        return None

    # Handle potential NoneType or unexpected types in businessCategoryName
    business_category_name = profile_item.get('businessCategoryName')
    if isinstance(business_category_name, str) and 'Brand' not in business_category_name:
        print(f"Brand business category is {business_category_name}")

        if 'latestPosts' in profile_item and profile_item.get('followersCount', 0) > 2000:
            sorted_posts = sorted(profile_item['latestPosts'], key=lambda x: x['likesCount'], reverse=True)
            top_posts = sorted_posts[:15]
            captions = ' '.join(post.get('caption', '') for post in top_posts)
            total_comments = sum(post.get('commentsCount', 0) for post in top_posts)
            total_likes = sum(post.get('likesCount', 0) for post in top_posts)

            engagement_rates_per_post = [(post['likesCount'] + post['commentsCount']) / profile_item['followersCount'] * 100 for post in top_posts]
            normalized_average_engagement_rate = sum(engagement_rates_per_post) / len(engagement_rates_per_post) if engagement_rates_per_post else 0
            
            image_url= profile_item.get('profilePicUrl', '')
            response = query_image_info(image_url)
            # print(response)
            gender, age = extract_gender_age(response)
            print(gender)

            if (brand_gender == "both" and gender != "null") or gender == brand_gender:
                return {
                    "creator_name": influencer_account,
                    "full_name": profile_item.get('fullName', ''),
                    "url": profile_item.get('url', ''),
                    "profile_pic": profile_item.get('profilePicUrl', ''),
                    "time_extracted": datetime.now(),
                    "total_captions": captions,
                    "total_likes": total_likes,
                    "total_comments": total_comments,
                    "followers_count": profile_item.get('followersCount', 0),
                    "engagement_rate": normalized_average_engagement_rate,
                    "gender": gender,
                    "age": age
                }
            else:
                return None

        return None


def z_score_normalization(engagement_rates):
    mean = sum(engagement_rates) / len(engagement_rates)
    std_dev = (sum((x - mean) ** 2 for x in engagement_rates) / len(engagement_rates)) ** 0.5
    return [(x - mean) / std_dev for x in engagement_rates if std_dev != 0]

def get_country_from_instagram(username):

    """
    Helps to find whether the influencer belongs to USA region or not
    """
    url = "https://instagram-scraper-api2.p.rapidapi.com/v1/info"
    querystring = {"username_or_id_or_url": username, "include_about": "true"}
    headers = {
        "X-RapidAPI-Key": rapid_api_key, 
        "X-RapidAPI-Host": "instagram-scraper-api2.p.rapidapi.com"
    }

    try:
        response = requests.get(url, headers=headers, params=querystring)
        response.raise_for_status()  # Raises an HTTPError for bad responses
        country = response.json().get('data', {}).get('about', {}).get('country', '')

        if country == "United States":
            print(f"{username} is from the United States.")
            time.sleep(5)
            return True
        else:
            print(f"{username} is not from the United States.")
            time.sleep(5)
            return False

    except requests.exceptions.HTTPError as e:
        print(f"HTTP error occurred while fetching country data for {username}: {e}")
    except requests.exceptions.RequestException as e:
        print(f"Error fetching country data for {username}: {e}")

    return False  # Return False if any exceptions occur or if not from the US

# process_influencer_data('oliviasever','both')