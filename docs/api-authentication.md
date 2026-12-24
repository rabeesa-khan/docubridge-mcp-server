# API Authentication

## Overview

The NexaDesk API allows developers to access workspace data and integrate support features into their applications.

API requests must include a valid API key for authentication.

## Creating an API Key

To create an API key:

1. Sign in to NexaDesk.
2. Open Settings.
3. Navigate to Developer Settings.
4. Select API Keys.
5. Choose Create New Key.
6. Enter a descriptive name for the key.
7. Confirm creation and securely store the generated key.

The full API key is displayed only when it is first created.

## Sending an Authenticated Request

Include the API key in the HTTP Authorization header using the Bearer scheme.

Example:

`Authorization: Bearer YOUR_API_KEY`

Requests without a valid API key may be rejected.

## API Key Expiration

API keys can have an expiration date. Once a key expires, it can no longer authenticate API requests.

Create a replacement key before the existing key expires to avoid service interruptions.

## Rotating an API Key

Key rotation means replacing an existing API key with a new one.

Recommended process:

1. Create a replacement API key.
2. Update your application configuration.
3. Test API requests using the new key.
4. Revoke the old key after confirming the replacement works.

## Revoking an API Key

To revoke a key:

1. Open Developer Settings.
2. Select API Keys.
3. Find the key you want to revoke.
4. Select Revoke.
5. Confirm the action.

A revoked key cannot be used again.

## Common Authentication Errors

- **401 Unauthorized:** The API key is missing, invalid, or expired.
- **403 Forbidden:** Authentication succeeded, but the account does not have permission to access the requested resource.
- **429 Too Many Requests:** The API rate limit has been exceeded.

Check your API key and account permissions when authentication requests fail.