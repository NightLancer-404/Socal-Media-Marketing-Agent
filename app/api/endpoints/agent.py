import logging
from http import HTTPStatus
from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from app.api.controllers.agent import PostCRUD
from app.utils.groq_writer import generate_drafts_with_langchain
from app.schemas.content import TopicInput, ApproveIn, PublishIn


router = APIRouter()
logger = logging.getLogger("post_agent")
logging.basicConfig(level=logging.INFO)


@router.post("/generate")
async def generate_content(payload: TopicInput):
    try:
        controller = PostCRUD()
        logger.info(f"[Generate] Generating drafts for topics: {', '.join(payload.topics)}")
        drafts = generate_drafts_with_langchain(payload.topics)

        post_data = {
            "topic": ", ".join(payload.topics),
            "blog": drafts.get("blog", {}),
            "linkedin": drafts.get("linkedin", {}),
            "whatsapp": drafts.get("whatsapp", {}),
        }

        response = controller.create_post(post_data=post_data)
        logger.info("[Generate] Drafts successfully saved to DynamoDB.")

        return JSONResponse(
            content={
                "message": "Content generated successfully.",
                "data": response
            },
            status_code=HTTPStatus.CREATED,
        )

    except Exception as e:
        logger.exception("[Generate] Unexpected error during generation.")
        raise HTTPException(status_code=500, detail="Internal Server Error")


@router.put("/approve")
async def approve_post(payload: ApproveIn):
    try:
        controller = PostCRUD()

        # ✅ Step 1: Check if post exists
        existing_post = controller.get_post_by_id(post_id=payload.postId)
        if not existing_post:
            logger.warning(f"[Approve] Post {payload.postId} not found in database.")
            return JSONResponse(
                content={"message": f"Post with ID '{payload.postId}' not found."},
                status_code=HTTPStatus.NOT_FOUND,
            )

        # ✅ Step 2: Update status if post exists
        updated = controller.update_status(payload.postId, payload.status)
        logger.info(f"[Approve] Post {payload.postId} updated to '{payload.status}'.")

        # ✅ Step 3: Dynamic response message based on status
        normalized_status = payload.status.strip().lower()

        if normalized_status == "approved":
            message = "Post approved successfully."
        elif normalized_status in ("rejected", "declined", "denied"):
            message = "Post rejected successfully."
        else:
            message = f"Post status updated to '{payload.status}'."

        return JSONResponse(
            content={"message": message},
            status_code=HTTPStatus.OK,
        )

    except Exception as e:
        logger.exception("[Approve] Unexpected error during approval.")
        raise HTTPException(status_code=500, detail="Internal Server Error")


@router.get("/publish")
async def publish_post(payload: PublishIn):
    try:
        controller = PostCRUD()
        post_item = controller.get_post_by_id(payload.postId)

        if not post_item:
            raise HTTPException(status_code=404, detail="Post not found")

        result = {"platforms": {}}

        for platform in payload.platforms:
            platform_data = post_item.get(platform)
            if platform_data:
                result["platforms"][platform] = platform_data
            else:
                logger.warning(f"[Publish] Platform '{platform}' not found for postId={payload.postId}")

        logger.info(f"[Publish] Returning data for platforms: {', '.join(payload.platforms)}")

        return JSONResponse(
            status_code=HTTPStatus.OK,
            content={
                "message": "Published Successfully",
                "data": result,
            },
        )

    except Exception:
        logger.exception("[Publish] Unexpected error during publishing.")
        raise HTTPException(status_code=500, detail="Internal Server Error")