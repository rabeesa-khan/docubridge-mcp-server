# Troubleshooting

## Unable to Sign In

If you cannot sign in to NexaDesk:

1. Check that your email address is correct.
2. Confirm that your password is correct.
3. Check whether Caps Lock is enabled.
4. If you forgot your password, use the Forgot Password option.
5. Make sure your account has been verified.

If the problem continues, contact your workspace administrator.

## Verification Email Not Received

If you do not receive an account verification email:

1. Check your spam or junk folder.
2. Confirm that you entered the correct email address.
3. Wait a few minutes and check again.
4. Request another verification email if the option is available.

## API Returns 401 Unauthorized

A 401 response usually means the API request could not be authenticated.

Possible causes:

- API key is missing.
- API key is incorrect.
- API key has expired.
- Authorization header is incorrectly formatted.

Check the API Authentication documentation for the correct Bearer token format.

## API Returns 403 Forbidden

A 403 response means the request was authenticated, but the account does not have permission to access the requested resource.

Check your workspace role and required permissions.

## API Returns 429 Too Many Requests

A 429 response means the API rate limit has been exceeded.

Wait before sending additional requests and review your application's request frequency.

## Support Tickets Not Loading

If support tickets do not load:

1. Check your internet connection.
2. Refresh the NexaDesk page.
3. Sign out and sign in again.
4. Try a supported modern browser.
5. Contact support if the issue continues.

## Dashboard Display Problems

If the dashboard appears incorrectly:

- Update your browser.
- Clear the browser cache.
- Disable browser extensions temporarily.
- Try opening NexaDesk in another supported browser.

## Contacting Support

If none of these steps resolve the issue, contact your workspace administrator or NexaDesk support. Include the error message and a short description of the problem.