import msal
import os

# Microsoft application configuration
CLIENT_ID = os.getenv("AZURE_CLIENT_ID", "<YOUR_CLIENT_ID>")
AUTHORITY = os.getenv(
    "AZURE_AUTHORITY",
    "https://login.microsoftonline.com/consumers",
)
SCOPES = ["User.Read", "Mail.Read", "Mail.Send", "Files.ReadWrite"]

def get_access_token():
    """
    Initiates device flow authentication and returns a valid access token.
    Handles the login process centrally for all Graph API requests.
    """
    app = msal.PublicClientApplication(
        CLIENT_ID,
        authority=AUTHORITY
    )

    # Check token cache first if available, otherwise trigger device flow
    accounts = app.get_accounts()
    if accounts:
        result = app.acquire_token_silent(SCOPES, account=accounts[0])
        if result and "access_token" in result:
            return result["access_token"]

    flow = app.initiate_device_flow(scopes=SCOPES)

    if "user_code" not in flow:
        raise Exception("Could not start authentication flow: " + str(flow))

    print("\nOpen this website:")
    print(flow["verification_uri"])

    print("\nEnter this code:")
    print(flow["user_code"])

    print("\nWaiting for Microsoft sign-in...")

    result = app.acquire_token_by_device_flow(flow)

    if "access_token" not in result:
        print("Authentication failed:")
        print(result.get("error_description"))
        raise SystemExit(1)

    print("\nAuthentication successful!")
    return result["access_token"]

if __name__ == "__main__":
    # Test authentication independently
    token = get_access_token()
    print("Token obtained successfully (length):", len(token))