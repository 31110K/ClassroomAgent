from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

SCOPES = [
    "https://www.googleapis.com/auth/calendar.readonly"
]

def get_calendar_service():

    creds = Credentials.from_authorized_user_file(
        "token.json",
        SCOPES
    )

    return build(
        "calendar",
        "v3",
        credentials=creds
    )

def get_events(calendar_id):

    service = get_calendar_service()

    events = (
        service.events()
        .list(
            calendarId=calendar_id,
            maxResults=100
        )
        .execute()
    )

    return events.get(
        "items",
        []
    )