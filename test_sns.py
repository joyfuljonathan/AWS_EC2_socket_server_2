import boto3

sns = boto3.client("sns", region_name="ap-northeast-3")  # CHANGE if needed

TOPIC_ARN = "arn:aws:sns:ap-northeast-3:620424810186:websocket-user-connected:b9004400-c508-46d2-b09c-b2ba1597d8db"

print("ARN:", repr(TOPIC_ARN))

sns.publish(
    TopicArn=TOPIC_ARN,
    Subject="SNS test",
    Message="If you get this, SNS works."
)

print("Publish succeeded")
