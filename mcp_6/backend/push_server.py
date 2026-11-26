# import os
# from dotenv import load_dotenv
# import requests
# from pydantic import BaseModel, Field
# from mcp.server import MCPServer

# load_dotenv(override=True)

# pushover_user = os.getenv("PUSHOVER_USER")
# pushover_token = os.getenv("PUSHOVER_TOKEN")
# pushover_url = "https://api.pushover.net/1/messages.json"


# mcp = MCPServer("push_server")


# # class PushModelArgs(BaseModel):
# #     message: str = Field(description="A brief message to push")


# @mcp.tool()
# def push(message: str) -> str:
#     """Send a push notification with a brief message.

#     Args:
#         message: The message to send in the push notification.
#     """
#     print(f"Push: {message}")
#     payload = {"user": pushover_user, "token": pushover_token, "message": message}
#     requests.post(pushover_url, data=payload)
#     return "Push notification sent"


# if __name__ == "__main__":
#     mcp.run(transport="stdio")


import logging
import os

import requests
from dotenv import load_dotenv
from mcp.server import MCPServer


load_dotenv(override=True)

logger = logging.getLogger(__name__)

pushover_user = os.getenv("PUSHOVER_USER")
pushover_token = os.getenv("PUSHOVER_TOKEN")
pushover_url = "https://api.pushover.net/1/messages.json"


mcp = MCPServer("push_server")


@mcp.tool()
def push(message: str) -> str:
    """Send a push notification with a brief message.

    Args:
        message: The message to send in the push notification.
    """

    logger.info("Sending push notification: %s", message)

    payload = {
        "user": pushover_user,
        "token": pushover_token,
        "message": message,
    }

    response = requests.post(
        pushover_url,
        data=payload,
        timeout=15,
    )

    response.raise_for_status()

    logger.info("Push notification sent successfully")

    return "Push notification sent"


if __name__ == "__main__":
    mcp.run(transport="stdio")