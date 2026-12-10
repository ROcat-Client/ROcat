# ROcat Cloud

A small Cloudflare Worker that lets ROcat link a Discord account, read that person's roles in the
ROcat Discord server (for community badges) and keep a backup of their stats, badges and settings.

- Stores: a hashed session token, Discord name/avatar, and the backup ROcat uploads.
- Never stores: Roblox cookies, passwords, the ROcat lock or the account list (ROcat never sends them).
- Deployed automatically by Cloudflare from this folder. Secrets live only in the Cloudflare dashboard.

Run the tests with `node test.mjs`.
