import tmdbsimple as tmdb
class TMDBClient:
    def __init__(self, api_key):
        tmdb.API_KEY = api_key
        tmdb.REQUESTS_TIMEOUT = 5  # seconds, for both connect and read
        self.search = tmdb.Search()
        self.base_url = "https://image.tmdb.org/t/p/w500"

    def search_tv_show(self, query):
        response = ''
        response = self.search.tv(query=query)
        if 'results' in response:
            for result in response['results']:
                if 'poster_path' in result and result['poster_path']:
                    full_url = self.base_url + result['poster_path']
                    print(f"Title: {result.get('name', 'N/A')}")
                    print(f"Image URL: {full_url}\n") 
                    return full_url
        return ''