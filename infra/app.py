"""Minimal keyframe AgentCore stack. References the existing team bucket."""
import aws_cdk as cdk
from aws_cdk import aws_iam as iam


class KeyframeStack(cdk.Stack):
    def __init__(self, scope, identity, **kwargs):
        super().__init__(scope, identity, **kwargs)
        image = cdk.CfnParameter(self,'AgentImage',description='ARM64 agent image built with containers/agent.Dockerfile from repository root')
        bucket = cdk.CfnParameter(self,'ExistingBucket',default='nba-hackathon-155405193922-team22')
        boundary = iam.ManagedPolicy.from_managed_policy_arn(self,'Boundary',f'arn:aws:iam::{self.account}:policy/NBAHackathonParticipantBoundary')
        role = iam.Role(self,'AgentRole',assumed_by=iam.ServicePrincipal('bedrock-agentcore.amazonaws.com'),permissions_boundary=boundary)
        role.add_to_policy(iam.PolicyStatement(actions=['s3:GetObject','s3:GetObjectVersion'],resources=[f'arn:aws:s3:::{bucket.value_as_string}/inputs/*']))
        role.add_to_policy(iam.PolicyStatement(actions=['s3:PutObject'],resources=[f'arn:aws:s3:::{bucket.value_as_string}/keyframe-runs/*']))
        role.add_to_policy(iam.PolicyStatement(actions=['bedrock:InvokeModel','bedrock:InvokeModelWithResponseStream'],resources=[
            'arn:aws:bedrock:*::foundation-model/anthropic.claude-sonnet-4-6',
            f'arn:aws:bedrock:*:{self.account}:inference-profile/global.anthropic.claude-sonnet-4-6']))
        role.add_to_policy(iam.PolicyStatement(actions=['ecr:GetAuthorizationToken'],resources=['*']))
        role.add_to_policy(iam.PolicyStatement(actions=['ecr:BatchGetImage','ecr:GetDownloadUrlForLayer'],resources=[f'arn:aws:ecr:{self.region}:{self.account}:repository/*']))
        role.add_to_policy(iam.PolicyStatement(actions=['logs:CreateLogGroup','logs:CreateLogStream','logs:PutLogEvents','logs:DescribeLogStreams','logs:DescribeLogGroups'],resources=['*']))
        runtime = cdk.CfnResource(self,'AgentRuntime',type='AWS::BedrockAgentCore::Runtime',properties={
            'AgentRuntimeName':'Team22Keyframes','AgentRuntimeArtifact':{'ContainerConfiguration':{'ContainerUri':image.value_as_string}},
            'RoleArn':role.role_arn,'NetworkConfiguration':{'NetworkMode':'PUBLIC'},'ProtocolConfiguration':'HTTP',
            'EnvironmentVariables':{'PRIVATE_BUCKET':bucket.value_as_string}})
        runtime.node.add_dependency(role)
        if role.node.try_find_child('DefaultPolicy'):
            runtime.node.add_dependency(role.node.find_child('DefaultPolicy'))
        cdk.CfnOutput(self,'AgentRuntimeArn',value=runtime.ref)
        cdk.CfnOutput(self,'ExistingBucketName',value=bucket.value_as_string)


if __name__ == '__main__':
    app = cdk.App(context={'@aws-cdk/core:permissionsBoundary':{'name':'NBAHackathonParticipantBoundary'}})
    KeyframeStack(app,'Team22Keyframes',env=cdk.Environment(account='155405193922',region='us-east-1'))
    app.synth()
