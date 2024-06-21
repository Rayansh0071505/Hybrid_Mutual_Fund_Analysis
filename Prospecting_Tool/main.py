from app.get_brand_data import get_brand_data
from app.ideal_influencer import related_account
from app.tagged_user import process_tagged_user_influencer,process_tag_competitor_account
from fastapi import FastAPI
import uvicorn
import os
import logging
from fastapi.middleware.cors import CORSMiddleware


app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],  # Allows all headers
)

@app.get("/start_scheduler/{prospecting_id}")
def start_scheduler_endpoint(prospecting_id: str):
    try:
        get_brand_data(prospecting_id)
        related_account(prospecting_id)
        process_tagged_user_influencer(prospecting_id)
        process_tag_competitor_account(prospecting_id)
    except Exception as e:
        return {"error": f"Failed to start scheduler for campaign_id: {prospecting_id}", "details": str(e)}
    
if __name__ == "__main__":  
    # Run the FastAPI app
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=10000)