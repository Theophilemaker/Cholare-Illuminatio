"""Talks to YouTube for the one channel of the choir. The video goes through our server in small parts, because then a weak
connection can continue where it stopped, and the browser never sees a key of the channel."""
import httpx

from ..core.config import get_settings
from ..core.security import decrypt

SCOPE = "https://www.googleapis.com/auth/youtube"
AUTH, TOKEN = "https://accounts.google.com/o/oauth2/v2/auth", "https://oauth2.googleapis.com/token"
API, UPLOAD = "https://www.googleapis.com/youtube/v3", "https://www.googleapis.com/upload/youtube/v3/videos"
PART = 15 * 256 * 1024  # YouTube wants multiples of 256 KB, and Vercel accepts requests up to 4.5 MB


class YouTubeError(Exception):
    """The message is safe to show."""


def why(r: httpx.Response) -> str:
    try:
        reason = r.json()["error"]["errors"][0]["reason"]
    except (ValueError, KeyError, IndexError, TypeError):
        reason = ""
    return {"quotaExceeded": "YouTube allows no more uploads today. Try again tomorrow.", "uploadLimitExceeded": "This channel has reached the upload limit of YouTube. Try again tomorrow.",
            "youtubeSignupRequired": "This Google account has no YouTube channel yet. Create one on YouTube first.", "accessNotConfigured": "Switch on “YouTube Data API v3” in the Google Cloud project first.",
            "forbidden": "YouTube does not allow this for the connected channel."}.get(reason, f"YouTube answered with error {r.status_code}.")


def call(method: str, url: str, **k) -> httpx.Response:
    try:
        return httpx.request(method, url, timeout=k.pop("timeout", 25), **k)
    except httpx.HTTPError:
        raise YouTubeError("YouTube could not be reached. Please try again.")


def exchange(code: str, verifier: str, redirect: str) -> dict:
    c = get_settings()
    r = call("POST", TOKEN, data={"grant_type": "authorization_code", "code": code, "client_id": c.google_client_id, "client_secret": c.google_client_secret, "redirect_uri": redirect, "code_verifier": verifier})
    if r.status_code != 200:
        raise YouTubeError("Google did not accept the connection. Please try again.")
    return r.json()


def access_token(refresh_enc: str) -> str:
    c = get_settings()
    r = call("POST", TOKEN, data={"grant_type": "refresh_token", "refresh_token": decrypt(refresh_enc), "client_id": c.google_client_id, "client_secret": c.google_client_secret})
    if r.status_code != 200:
        raise YouTubeError("The connection to YouTube has ended. Connect the channel again.")
    return r.json()["access_token"]


def revoke(refresh_enc: str) -> None:
    try:
        call("POST", "https://oauth2.googleapis.com/revoke", data={"token": decrypt(refresh_enc)}, timeout=8)
    except YouTubeError:
        pass


def channel(token: str) -> dict:
    r = call("GET", f"{API}/channels", params={"part": "snippet", "mine": "true"}, headers={"Authorization": f"Bearer {token}"})
    if r.status_code != 200:
        raise YouTubeError(why(r))
    if not r.json().get("items"):
        raise YouTubeError("This Google account has no YouTube channel yet. Create one on YouTube first.")
    x = r.json()["items"][0]
    return {"id": x["id"], "title": x["snippet"]["title"]}


def begin(token: str, title: str, description: str, privacy: str, for_kids: bool, size: int, mime: str) -> str:
    r = call("POST", UPLOAD, params={"uploadType": "resumable", "part": "snippet,status"}, headers={"Authorization": f"Bearer {token}", "X-Upload-Content-Length": str(size), "X-Upload-Content-Type": mime},
             json={"snippet": {"title": title, "description": description, "categoryId": "10"}, "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": for_kids}})
    if r.status_code != 200 or "location" not in r.headers:
        raise YouTubeError(why(r))
    return r.headers["location"]


def result(r: httpx.Response, size: int) -> dict:
    """{'sent': bytes that YouTube has} or, at the end, also {'video': …}"""
    if r.status_code in (200, 201):
        return {"sent": size, "video": r.json()}
    if r.status_code == 308:
        have = r.headers.get("range", "")
        return {"sent": int(have.rsplit("-", 1)[1]) + 1 if "-" in have else 0}
    if r.status_code == 404:
        raise YouTubeError("This upload has expired. Start it again.")
    raise YouTubeError(why(r))


def send(session: str, data: bytes, start: int, size: int) -> dict:
    return result(call("PUT", session, content=data, headers={"Content-Range": f"bytes {start}-{start + len(data) - 1}/{size}"}, timeout=50), size)


def where(session: str, size: int) -> dict:
    return result(call("PUT", session, content=b"", headers={"Content-Range": f"bytes */{size}"}), size)


def privacy_of(token: str, ids: list[str]) -> dict[str, str]:
    r = call("GET", f"{API}/videos", params={"part": "status", "id": ",".join(ids[:50])}, headers={"Authorization": f"Bearer {token}"})
    if r.status_code != 200:
        raise YouTubeError(why(r))
    return {x["id"]: x["status"]["privacyStatus"] for x in r.json().get("items", [])}
