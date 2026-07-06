from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

SCOPES = [
    "https://www.googleapis.com/auth/classroom.courses.readonly"
]

def get_courses():

    creds = Credentials.from_authorized_user_file(
        "token.json",
        SCOPES
    )

    service = build(
        "classroom",
        "v1",
        credentials=creds
    )

    response = (
        service
        .courses()
        .list()
        .execute()
    )

    return response.get(
        "courses",
        []
    )