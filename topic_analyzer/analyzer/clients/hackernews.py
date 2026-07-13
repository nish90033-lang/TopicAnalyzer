import requests
from datetime import datetime , timezone
import html

class HackerNewsClient:
    BASE_URL = "https://hn.algolia.com/api/v1"
    
    def search_posts(self,query,limit=25):
        url = f"{self.BASE_URL}/search"
        params = {
            "query":query,
            "tags":"story",
            "hitsPerPage" : limit,
        }
        try:
            response = requests.get(url,params=params,timeout=10)
            response.raise_for_status()
        except requests.RequestException as e:
            print(f"HN search failed for '{query}' {e}")
            return  []
        data = response.json()
        posts = []
        for hit in data.get("hits",[]):
            posts.append(self._normalize_post(hit))
        return posts
    
    def get_comments(self,post_id,limit=50):
        url = f"{self.BASE_URL}/items/{post_id}"
        try:
            response = requests.get(url,timeout=10)
            response.raise_for_status()
        except requests.RequestException as e:
            print(f"HN item fetch failed for post_id = {post_id} : {e}")
            return []
        
        data =response.json()
        comments= []
        self._flatten_comments(data.get("children",[]),comments)
        return comments[:limit]
    
    def _flatten_comments(self,children,accumulator):
        for child in children:
            if child.get("text"):
                accumulator.append(self._normalize_comment(child))
            if child.get("children"):
                self._flatten_comments(child["children"],accumulator)

    def _normalize_post(self,raw):
        return{
            "external_id": str(raw.get("objectID")),
            "title": html.unescape(raw.get("title", "")),
            "author": raw.get("author"),
            "url": raw.get("url") or f"https://news.ycombinator.com/item?id={raw.get('objectID')}",
            "score": raw.get("points", 0),
            "num_comments": raw.get("num_comments", 0),
            "created_utc": self._to_datetime(raw.get("created_at_i")),
        }
    def _normalize_comment(self,raw):
        return {
            "external_id": str(raw.get("id")),
            "author": raw.get("author"),
            "body": html.unescape(raw.get("text", "")),
            "score": 0,   
            "created_utc": self._to_datetime(raw.get("created_at_i")),
        }
    def _to_datetime(self,unix_ts):
        if unix_ts is None:
            return None
        return datetime.fromtimestamp(unix_ts,tz=timezone.utc)