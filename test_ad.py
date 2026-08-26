import lbc
client = lbc.Client()
res = client.search(
    locations=[lbc.City(lat=46.172795, lng=-1.113251, radius=10_000, city="La Rochelle")],
    category=lbc.Category.IMMOBILIER_LOCATIONS,
    limit=1
)
ad = res.ads[0]
print("Type of user:", type(ad.user))
try:
    print("User:", dir(ad.user))
    print("User name:", getattr(ad.user, 'name', None))
except Exception as e:
    print(e)
print("owner name from original json maybe?", getattr(ad, 'owner', None))
