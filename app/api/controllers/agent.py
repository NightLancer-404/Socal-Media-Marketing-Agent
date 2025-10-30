import logging
from datetime import datetime
from uuid import uuid4
from botocore.exceptions import ClientError
from app.db.dynamodb import DynamoDBClient


logger = logging.getLogger("post_crud")
logging.basicConfig(level=logging.INFO)


class PostCRUD:
    def __init__(self):
        try:
            self.client = DynamoDBClient("writerAgentData")
            logger.info("DynamoDB client initialized for table: Posts")
        except Exception as e:
            logger.error(f" Failed to initialize DynamoDB client: {e}")
            raise RuntimeError(f"DynamoDB client initialization failed: {e}")


    def create_post(self, post_data: dict):
        try:
            post_data.update({
                "postId": str(uuid4()),
                "status": "generated",
                "createdAt": datetime.utcnow().isoformat(),
                "updatedAt": datetime.utcnow().isoformat(),
            })

            self.client.put_item(item=post_data)
            logger.info(f"Post stored successfully (postId={post_data['postId']})")
            return post_data['postId']

        except ClientError as e:
            error_message = e.response.get("Error", {}).get("Message", "Unknown DynamoDB ClientError")
            logger.error(f"DynamoDB ClientError: {error_message}")
            raise

        except Exception as e:
            logger.error(f" Unexpected error creating post: {e}")
            raise


    def update_status(self, post_id: str, new_status: str):
        try:
            response = self.client.update_items(
                key={"postId": post_id},
                update_expression="SET #st = :status, updatedAt = :updatedAt",
                expression_attribute_names={"#st": "status"},
                expression_attributes={
                    ":status": new_status,
                    ":updatedAt": datetime.utcnow().isoformat(),
                },
            )
            logger.info(f"Post {post_id} status updated to '{new_status}'.")
            return response

        except ClientError as e:
            error_message = e.response.get("Error", {}).get("Message", "Unknown DynamoDB ClientError")
            logger.error(f" DynamoDB ClientError while updating status: {error_message}")
            raise

        except Exception as e:
            logger.error(f" Unexpected error updating post status: {e}")
            raise


    def get_post_by_id(self, post_id: str):
        try:
            item = self.client.get_item(key={"postId": post_id})
            if not item:
                logger.warning(f"No record found for postId={post_id}")
                return None
            logger.info(f"Retrieved post for postId={post_id}")
            return item

        except ClientError as e:
            error_message = e.response.get("Error", {}).get("Message", "Unknown DynamoDB ClientError")
            logger.error(f" DynamoDB ClientError while fetching post: {error_message}")
            raise

        except Exception as e:
            logger.error(f" Unexpected error fetching post: {e}")
            raise