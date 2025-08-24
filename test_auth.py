#!/usr/bin/env python3
"""
Test authentication with the API
"""
import httpx
from jose import jwt
from datetime import datetime, timedelta

# Generate a clean token
JWT_SECRET = "test-secret-change-in-production"

def create_token():
    payload = {
        "sub": "test-client",
        "iat": datetime.utcnow(),
        "exp": datetime.utcnow() + timedelta(hours=24)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")

async def test_auth():
    token = create_token()
    print(f"Generated token: {token}")
    print(f"Token length: {len(token)}")
    
    # Test the auth endpoint
    headers = {
        "Authorization": f"Bearer {token}"
    }
    
    async with httpx.AsyncClient(follow_redirects=True) as client:
        try:
            # Test auth required endpoint
            response = await client.get(
                "https://j3s1w67n-8000.inc1.devtunnels.ms/test-auth-required",
                headers=headers
            )
            print(f"\nAuth test response: {response.status_code}")
            print(f"Response text: {response.text}")
            if response.status_code == 200:
                print(f"Response JSON: {response.json()}")
            
            # Test session login
            response = await client.post(
                "https://j3s1w67n-8000.inc1.devtunnels.ms/xts/session/login",
                headers=headers,
                json={"forceRefresh": False}
            )
            print(f"\nSession login response: {response.status_code}")
            print(f"Response text: {response.text}")
            if response.status_code in [200, 201]:
                print(f"Response JSON: {response.json()}")
            
        except Exception as e:
            print(f"Error: {e}")

if __name__ == "__main__":
    import asyncio
    asyncio.run(test_auth())