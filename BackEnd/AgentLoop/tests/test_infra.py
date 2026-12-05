import tempfile
import unittest
try:
    import aws_cdk as cdk
    from aws_cdk.assertions import Template
    from infra.app import KeyframeStack
except ImportError:
    cdk = None


@unittest.skipUnless(cdk, 'CDK not installed')
class InfrastructureTests(unittest.TestCase):
    def test_keyframe_stack_reuses_bucket_and_has_no_old_workflow_resources(self):
        with tempfile.TemporaryDirectory() as output:
            app = cdk.App(outdir=output)
            template = Template.from_stack(KeyframeStack(app,'Test',env=cdk.Environment(account='155405193922',region='us-east-1')))
            template.resource_count_is('AWS::BedrockAgentCore::Runtime',1)
            for kind in ('S3::Bucket','ECS::TaskDefinition','DynamoDB::Table','SQS::Queue','Lambda::Function'):
                template.resource_count_is('AWS::'+kind,0)
            roles = template.find_resources('AWS::IAM::Role')
            self.assertTrue(roles)
            for role in roles.values():
                self.assertIn('PermissionsBoundary',role['Properties'])
            app.synth()
