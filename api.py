from flask import Flask, jsonify, request
import lbc

app = Flask(__name__)
client = lbc.Client()

@app.route("/search")
def search():
    # Location
    lat = float(request.args.get("lat", 46.1727954871057))
    lng = float(request.args.get("lng", -1.1132512251894504))
    radius = int(request.args.get("radius", 10_000))
    city = request.args.get("city", "La Rochelle")

    # Filters
    price_max = int(request.args.get("price_max", 600))
    limit = int(request.args.get("limit", 50))
    
    real_estate_type = request.args.get("real_estate_type")
    furnished = request.args.get("furnished")

    location = lbc.City(
        lat=lat,
        lng=lng,
        radius=radius,
        city=city,
    )

    kwargs = {}
    
    # Actually, Leboncoin API expects price in Euros, not cents!
    kwargs["price"] = [0, price_max]

    if real_estate_type:
        kwargs["real_estate_type"] = [real_estate_type]
    
    if furnished:
        kwargs["furnished"] = [furnished]

    result = client.search(
        locations=[location],
        category=lbc.Category.IMMOBILIER_LOCATIONS,
        sort=lbc.Sort.NEWEST,
        ad_type=lbc.AdType.OFFER,
        limit=limit,
        **kwargs
    )

    ads = []
    for ad in result.ads:
        # Extract surface from attributes
        surface = 0
        for attr in ad.attributes:
            if attr.key == "square":
                try:
                    surface = int(float(attr.value))
                except (ValueError, TypeError):
                    pass
                break

        ads.append({
            "id": ad.id,
            "subject": ad.subject,
            "body": getattr(ad, "body", ""),
            "price": ad.price,
            "surface": surface,
            "url": ad.url,
            "city": ad.location.city,
            "zipcode": ad.location.zipcode,
            "owner_name": ad.user.name if getattr(ad, "user", None) else "",
            "owner_type": "pro" if getattr(ad, "user", None) and getattr(ad.user, "is_pro", False) else "private",
            "first_publication_date": ad.first_publication_date,
            "images": ad.images[:1] if ad.images else [],
        })

    return jsonify(ads)


@app.route("/search_mac")
def search_mac():
    text = request.args.get("text", "mac mini")
    price_max = int(request.args.get("price_max", 700))
    limit = int(request.args.get("limit", 50))
    owner_type = request.args.get("owner_type")

    kwargs = {"price": [0, price_max]}
    if owner_type:
        kwargs["owner_type"] = lbc.OwnerType[owner_type.upper()]

    result = client.search(
        text=text,
        category=lbc.Category.ELECTRONIQUE_ORDINATEURS,
        sort=lbc.Sort.NEWEST,
        ad_type=lbc.AdType.OFFER,
        limit=limit,
        search_in_title_only=True,
        **kwargs
    )

    ads = []
    for ad in result.ads:
        ads.append({
            "id": ad.id,
            "subject": ad.subject,
            "body": getattr(ad, "body", ""),
            "price": ad.price,
            "url": ad.url,
            "city": ad.location.city,
            "zipcode": ad.location.zipcode,
            "owner_name": ad.user.name if getattr(ad, "user", None) else "",
            "owner_type": "pro" if getattr(ad, "user", None) and getattr(ad.user, "is_pro", False) else "private",
            "first_publication_date": ad.first_publication_date,
            "images": ad.images[:1] if ad.images else [],
        })

    return jsonify(ads)


import json
import re
import lzstring
from curl_cffi import requests as curl_requests

@app.route("/search_seloger")
def search_seloger():
    # Parameters with defaults for La Rochelle
    locations = request.args.get("locations", "POCOFR876")
    price_max = int(request.args.get("price_max", 800))
    limit = int(request.args.get("limit", 50))
    
    # SeLoger specific constants for apartments & rent
    url = f"https://www.seloger.com/classified-search?distributionTypes=Rent&estateTypes=Apartment&furnished=Full&locations={locations}&priceMax={price_max}&projectTypes=Stock"
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Accept-Language": "fr-FR,fr;q=0.9,en-US;q=0.8,en;q=0.7",
    }
    
    try:
        response = curl_requests.get(url, headers=headers, impersonate="chrome110")
        if response.status_code != 200:
            return jsonify({"error": f"Failed with status {response.status_code}"}), 500
            
        match = re.search(r'<script id="__UFRN_FETCHER__">(.*?)</script>', response.text, re.DOTALL)
        if not match:
            return jsonify([])
            
        content = match.group(1).strip()
        sub_match = re.search(r'=\s*(\{.*?\})\s*;?$', content, re.DOTALL)
        if not sub_match:
            return jsonify([])
            
        data = json.loads(sub_match.group(1))
        compressed = data.get("data", {}).get("classified-serp-init-data")
        if not compressed:
            return jsonify([])
            
        lz = lzstring.LZString()
        decompressed = lz.decompressFromBase64(compressed)
        if not decompressed:
            return jsonify([])
            
        page_data = json.loads(decompressed)
        classifieds_data = page_data.get("pageProps", {}).get("classifiedsData", {})
        
        ads = []
        for ad_id, ad in classifieds_data.items():
            if "rawData" not in ad:
                continue
                
            # Filter by property type to be safe
            if ad.get("rawData", {}).get("propertyType") != "APARTMENT":
                continue
                
            surface = ad.get("rawData", {}).get("surface", {}).get("main", 0)
            
            # Determine owner type
            owner_type = "pro"
            if ad.get("provider", {}).get("publisherType") == "PRIVATE":
                owner_type = "private"
                
            # Determine owner name
            owner_name = ""
            provider = ad.get("provider", {})
            if provider.get("contactCard", {}).get("title"):
                owner_name = provider["contactCard"]["title"]
            elif provider.get("intermediaryCard", {}).get("title"):
                owner_name = provider["intermediaryCard"]["title"]
                
            # Determine subject
            subject = ""
            if ad.get("mainDescription", {}).get("headline"):
                subject = ad["mainDescription"]["headline"]
            else:
                subject = ad.get("hardFacts", {}).get("title", "Appartement")
                
            # Date formatting (Leboncoin uses: 2024-05-01T12:00:00Z)
            pub_date = ad.get("metadata", {}).get("creationDate", "")
            
            # Images
            images = [img.get("url") for img in ad.get("gallery", {}).get("images", []) if img.get("url")]
            
            ads.append({
                "id": str(ad.get("id", ad_id)),
                "subject": subject,
                "body": ad.get("mainDescription", {}).get("description", ""),
                "price": float(ad.get("rawData", {}).get("price", 0)),
                "surface": surface,
                "url": ad.get("url", ""),
                "city": ad.get("location", {}).get("address", {}).get("city", ""),
                "zipcode": ad.get("location", {}).get("address", {}).get("zipCode", ""),
                "owner_name": owner_name,
                "owner_type": owner_type,
                "first_publication_date": pub_date,
                "images": images[:1] if images else [],
            })
            
        return jsonify(ads[:limit])
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001)
