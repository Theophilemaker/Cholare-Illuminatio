# YouTube and private videos

Both parts are optional. Without them you can still paste YouTube links under **Videos**.

## Part A: upload to YouTube from CIMS

You need the Google account that owns the YouTube channel of the choir.

1. Open https://console.cloud.google.com and create a project, for example *CIMS*.
2. Open **APIs & Services > Library**, search **YouTube Data API v3** and press **Enable**.
3. Open **Google Auth Platform** (or **OAuth consent screen**). Choose **External**, and fill in the name and your email. Under **Audience**, add the Google account of the channel as a **test user**.
4. Open **Clients > Create client > Web application**. Add these two **Authorised redirect URIs**, with your own website address:

       https://chorale-illuminatio.vercel.app/api/videos/youtube/callback
       https://chorale-illuminatio.vercel.app/api/auth/oauth/google/callback

   The second one is for *Continue with Google* on the sign-in page.
5. In Vercel, open the **server** project (cholare-illuminatio) > **Settings > Environment Variables**. Add `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET`. Redeploy.
6. In CIMS, open **Private videos > Upload to YouTube > Connect YouTube**. Sign in with the account of the channel and tick every box.

### What Google limits

- **Uploaded videos stay private at first.** YouTube allows only private uploads from a new Google project until it has checked the project. Two ways:
  - Open the video in YouTube Studio and try to change it to public. If YouTube locks it, upload that video on YouTube itself and paste the link in CIMS.
  - Ask for the check with the *YouTube API Services Audit and Quota Extension Form*.
- While the consent screen is in **Testing**, Google ends the connection after 7 days. CIMS then says **Connect again**. Choose **Publish app** to avoid this. Google shows a warning about an unverified app until it has verified yours.
- Google also sets a daily limit for uploads.

CIMS adds an uploaded video as a **draft**. Look at it, then publish it under **Website > Videos**. The button **Check who can watch** finds videos that are published in CIMS but hidden on YouTube.

## Part B: private videos

An unlisted YouTube link is not private. Private videos need their own storage. Cloudflare R2 is one choice. Check its current price and free amount before you start, because it asks for a payment card.

1. In Cloudflare, open **R2** and create a bucket, for example `cims-videos`. Leave public access **off**.
2. Create an **API token** with **Object Read & Write** for this bucket only. Copy the key, the secret and the S3 address.
3. In Vercel, add to the **server** project: `S3_ENDPOINT_URL` (https://ACCOUNT.r2.cloudflarestorage.com, without the bucket name), `S3_BUCKET`, `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY`. Leave `S3_REGION` as `auto`. If only videos should live there, leave `STORAGE_BACKEND` as it is. If pictures and files should live there too, set it to `s3` (see **System > Storage** in CIMS, or the Admin guide). Redeploy.
4. In CIMS, open **Developer > Video storage** and press **Allow this website**. If the key may not do this, copy the rule on that page into the bucket: **Settings > CORS policy**.
5. Add a first video under **Private videos** and watch it with a member account.

Amazon S3, Supabase Storage and Backblaze B2 work too. For any other provider, add its address as `STORAGE_ORIGIN` in the **website** project.

### How private is it?

- Only the people you choose can open a video. Each link ends after one hour.
- A person who may watch a video can still film the screen. No system can stop that.
- Ask the people in the video first, and the parents of children.
