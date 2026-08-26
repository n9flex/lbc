import requests
import json

url = "http://172.17.0.1:5001/search?lat=46.1727954871057&lng=-1.1132512251894504&radius=10000&price_max=800&real_estate_type=2&furnished=1&limit=5"
response = requests.get(url)

try:
    data = response.json()
    for i, ad in enumerate(data):
        print(f"\n--- Ad {i+1}: {ad.get('subject')} ---")
        print(f"Price: {ad.get('price')}€")
        print(f"Surface: {ad.get('surface')} m²")
        print(f"Owner Name: {ad.get('owner_name')}")
        print(f"Owner Type: {ad.get('owner_type')}")
        body = ad.get('body', '')
        print(f"Body length: {len(body)} chars")
        print(f"Body preview: {body[:100]}..." if len(body) > 100 else f"Body: {body}")
except Exception as e:
    print(f"Error parsing JSON: {e}")
    print(f"Response text: {response.text[:500]}")
