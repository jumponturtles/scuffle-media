# Scuffle posts queue

Drop one `.json` file per post in `queue/`. Every 15 minutes the "Scuffle poster" GitHub Action posts anything whose time has passed to the Scuffle TCG Facebook Page and/or Instagram, then records it in `posted.json` so it never posts twice.

```json
{
  "time": "2026-12-21T12:00:00-06:00",
  "platforms": ["facebook", "instagram"],
  "text": "Caption here",
  "image": "social/week1/p1.jpg"
}
```

- `time`: when to post, with the Central offset (-06:00).
- `image`: a picture in this repo (or any public https link). Instagram needs one.
- To post right away, set a time in the past.

X and TikTok stay on Buffer (X charges per API post; TikTok doesn't approve tools for your own accounts).
