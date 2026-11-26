import httpx

from backend.discovery import search_serpapi


def test_serpapi_adapter():
    def endpoint(request):
        assert request.url.host == "serpapi.com"
        assert request.url.params["q"] == "Kafe İstanbul, Türkiye"
        return httpx.Response(200, json={"local_results": [
            {"title": "Örnek Kafe", "place_id": "abc", "reviews": 45, "rating": 4.2},
            {"title": "Bozuk kayıt", "rating": 8},
        ]})

    with httpx.Client(transport=httpx.MockTransport(endpoint)) as client:
        listings = search_serpapi(client, "test-key", "İstanbul", "Kafe")
        assert len(listings) == 1
        assert listings[0].external_id == "abc"
