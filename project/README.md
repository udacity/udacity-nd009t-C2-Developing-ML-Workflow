# Scones Unlimited submission artifacts

This directory contains the local implementation work for the project.

- `starter.ipynb` - data staging, SageMaker training/deployment, data capture, workflow testing, and monitoring cells.
- `lambda.py` - deployable Python handlers for S3 serialization, SageMaker endpoint invocation, and threshold filtering.
- `step_function.json` - Amazon States Language workflow definition. Replace the account and region placeholders and confirm Lambda names before deployment.

Running the notebook's AWS cells uploads data and creates billable training and endpoint resources. These steps and all Lambda and Step Functions deployment and execution require AWS credentials and must be performed separately.

Before AWS deployment:

1. Run the notebook on a SageMaker notebook instance with an execution role that permits S3, SageMaker training, endpoint, and model-monitor operations.
2. Deploy `serialize_image_handler`, `classify_image_handler`, and `filter_inferences_handler` as separate Lambda functions.
3. Set `SAGEMAKER_ENDPOINT_NAME` on the classifier Lambda to the notebook's printed endpoint name.
4. The Lambda filter and notebook visualizations default to `0.93`. If overriding the Lambda `THRESHOLD` environment variable, update the notebook's `THRESHOLD` to the same value.
5. Grant the serialization Lambda `s3:GetObject`, the classifier Lambda `sagemaker:InvokeEndpoint`, and the Step Functions role permission to invoke all three Lambdas.
6. Replace the placeholders in `step_function.json`, deploy it in Step Functions, and execute test cases created from `test/`.
7. Download model-monitor capture files and set `data_path` only after captures exist.
