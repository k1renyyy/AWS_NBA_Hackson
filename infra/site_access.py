"""Grant the existing Team22 CloudFront distribution access to web objects only."""
import aws_cdk as cdk
from aws_cdk import aws_s3 as s3

app = cdk.App(outdir='artifacts/site-deployment/cdk.out', context={'@aws-cdk/core:permissionsBoundary': {'name':'NBAHackathonParticipantBoundary'}})
stack = cdk.Stack(app, 'Team22SiteAccess', env=cdk.Environment(account='155405193922', region='us-east-1'))
bucket = 'nba-hackathon-155405193922-team22'
s3.CfnBucketPolicy(stack, 'CloudFrontWebRead', bucket=bucket, policy_document={
    'Version':'2012-10-17',
    'Statement':[{'Sid':'AllowTeam22CloudFrontWebRead','Effect':'Allow',
        'Principal':{'Service':'cloudfront.amazonaws.com'},'Action':'s3:GetObject',
        'Resource':f'arn:aws:s3:::{bucket}/web/*',
        'Condition':{'StringEquals':{'AWS:SourceArn':'arn:aws:cloudfront::155405193922:distribution/E39Z9ZWSMUMK7L'}}}]
})
cdk.CfnOutput(stack, 'WebsiteURL', value='https://d2bpx2nnnx8qjy.cloudfront.net/')
assembly=app.synth()
