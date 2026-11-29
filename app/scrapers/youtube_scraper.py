import requests
from datetime import datetime, timezone
from app.core.config import settings

YOUTUBE_CHANNELS = {
    "Telefuturo": "@TelefuturoPy",
    "NPY": "@npypy",
    "ABC TV Paraguay": "@abctvpy",
    "SNT": "@sntparaguay"
}

_RESOLVED_PLAYLISTS: dict[str, str] = {}

def _get_uploads_playlist(channel_name: str, identifier: str) -> str | None:
    if channel_name in _RESOLVED_PLAYLISTS:
        return _RESOLVED_PLAYLISTS[channel_name]

    if identifier.startswith("UC"):
        playlist_id = "UU" + identifier[2:]
        _RESOLVED_PLAYLISTS[channel_name] = playlist_id
        return playlist_id

    handle = identifier if identifier.startswith("@") else f"@{identifier}"
    url = (
        f"https://www.googleapis.com/youtube/v3/channels"
        f"?part=contentDetails&forHandle={handle}&key={settings.YOUTUBE_API_KEY}"
    )
    try:
        res = requests.get(url, timeout=8)
        data = res.json()
        items = data.get("items", [])
        if items:
            playlist_id = items[0]["contentDetails"]["relatedPlaylists"]["uploads"]
            _RESOLVED_PLAYLISTS[channel_name] = playlist_id
            return playlist_id
    except Exception as e:
        print(f"⚠️ Error resolviendo canal YouTube ({channel_name}): {e}")
    return None

def fetch_youtube_items() -> list[dict]:
    items = []
    if not settings.YOUTUBE_API_KEY:
        return items

    for channel_name, identifier in YOUTUBE_CHANNELS.items():
        playlist_id = _get_uploads_playlist(channel_name, identifier)
        if not playlist_id:
            continue

        url = (
            f"https://www.googleapis.com/youtube/v3/playlistItems"
            f"?part=snippet&playlistId={playlist_id}&maxResults=30&key={settings.YOUTUBE_API_KEY}"
        )
        try:
            res = requests.get(url, timeout=8)
            data = res.json()
            if "error" in data:
                print(f"❌ API YouTube ({channel_name}): {data['error'].get('message')}")
                continue

            for entry in data.get("items", []):
                snippet = entry.get("snippet", {})
                video_id = snippet.get("resourceId", {}).get("videoId")
                if not video_id:
                    continue

                pub_str = snippet.get("publishedAt", "")
                try:
                    pub_dt = datetime.fromisoformat(pub_str.replace("Z", "+00:00"))
                except Exception:
                    pub_dt = datetime.now(timezone.utc)

                thumbs = snippet.get("thumbnails", {})
                thumb_url = thumbs.get("high", {}).get("url") or thumbs.get("default", {}).get("url")

                items.append({
                    "url": f"https://www.youtube.com/watch?v={video_id}",
                    "channel_type": "TV",
                    "source_name": f"TV / YouTube - {channel_name}",
                    "title": snippet.get("title", ""),
                    "summary": snippet.get("description", ""),
                    "media_url": thumb_url,
                    "published_at": pub_dt
                })
        except Exception as e:
            print(f"⚠️ Error conexión YouTube ({channel_name}): {e}")

    return items