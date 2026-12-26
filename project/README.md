# Scones Unlimited submission artifacts

This directory contains the local implementation work for the project.

- `starter.ipynb` - data staging, SageMaker training/deployment, data capture, workflow testing, and monitoring cells.
- `lambda.py` - deployable Python handlers for S3 serialization, SageMaker endpoint invocation, and threshold filtering.
- `step_function.json` - Amazon States Language workflow definition. Replace the account and region placeholders and confirm Lambda names before deployment.

The notebook and artifacts do not provision AWS resources. AWS credentials, SageMaker endpoints, Lambda functions, S3 objects, and Step Functions executions are intentionally left for the user's AWS console or authenticated SageMaker environment.

Before AWS deployment:

1. Run the notebook on a SageMaker notebook instance with an execution role that permits S3, SageMaker training, endpoint, and model-monitor operations.
2. Deploy `serialize_image_handler`, `classify_image_handler`, and `filter_inferences_handler` as separate Lambda functions.
3. Set `SAGEMAKER_ENDPOINT_NAME` on the classifier Lambda to the notebook's printed endpoint name.
4. Set `THRESHOLD` on the filter Lambda to `0.93` or the threshold chosen in notebook evaluation.
5. Grant the serialization Lambda `s3:GetObject`, the classifier Lambda `sagemaker:InvokeEndpoint`, and the Step Functions role permission to invoke all three Lambdas.
6. Replace the placeholders in `step_function.json`, deploy it in Step Functions, and execute test cases created from `test/`.
7. Download model-monitor capture files and set `data_path` only after captures exist.
