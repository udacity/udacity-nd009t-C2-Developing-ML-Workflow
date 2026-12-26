"""Handlers for the Scones Unlimited Step Functions workflow.

Deploy serialize_image_handler and classify_image_handler to separate Lambda
functions, then deploy filter_inferences_handler as the final Lambda.
Each AWS handler is written for Python 3.8+.
"""

import base64
import json
import os

import boto3


def _body(event):
    """Return the workflow payload, whether it is nested in a Step response."""
    if "body" in event:
        body = event["body"]
        if isinstance(body, str):
            return json.loads(body)
        if isinstance(body, dict):
            return body
    return event


def serialize_image_handler(event, context):
    """Read an image from S3 and add its base64 representation to the payload."""
    key = event["s3_key"]
    bucket = event["s3_bucket"]
    boto3.client("s3").download_file(bucket, key, "/tmp/image.png")

    with open("/tmp/image.png", "rb") as image_file:
        image_data = base64.b64encode(image_file.read()).decode("utf-8")

    body = {
        "image_data": image_data,
        "s3_bucket": bucket,
        "s3_key": key,
        "inferences": [],
    }
    return {"statusCode": 200, "body": body}


def classify_image_handler(event, context):
    """Invoke the SageMaker endpoint and add the confidence vector."""
    payload = _body(event)
    endpoint_name = os.environ["SAGEMAKER_ENDPOINT_NAME"]
    image = base64.b64decode(payload["image_data"])

    response = boto3.client("sagemaker-runtime").invoke_endpoint(
        EndpointName=endpoint_name,
        ContentType="image/png",
        Body=image,
    )
    response_body = response["Body"].read()
    if isinstance(response_body, bytes):
        response_body = response_body.decode("utf-8")

    inferences = json.loads(response_body)
    payload["inferences"] = inferences
    return {"statusCode": 200, "body": payload}


def filter_inferences_handler(event, context):
    """Fail loudly when no confidence value meets the configured threshold."""
    payload = _body(event)
    inferences = payload["inferences"]
    if isinstance(inferences, str):
        inferences = json.loads(inferences)

    threshold = float(os.environ.get("THRESHOLD", "0.93"))
    if not any(float(confidence) >= threshold for confidence in inferences):
        raise RuntimeError("THRESHOLD_CONFIDENCE_NOT_MET")

    payload["inferences"] = inferences
    return {"statusCode": 200, "body": payload}
