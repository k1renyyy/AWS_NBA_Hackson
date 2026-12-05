"""CLI: AWS-only keyframe processing without the old web/publishing workflow."""
import argparse
import json
from pathlib import Path
from .keyframe_aws import Claude, session
from .keyframe_cloud import CloudMedia
from .keyframe_loop import KeyframeLoop


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--video', required=True)
    parser.add_argument('--notes', required=True)
    parser.add_argument('--output', required=True, help='New output directory; existing directories are rejected')
    parser.add_argument('--bucket', required=True, help='Existing team S3 bucket')
    parser.add_argument('--source-key', help='Reuse this existing S3 video; local --video must have the same SHA-256')
    parser.add_argument('--source-version', help='Required immutable S3 version for --source-key')
    args = parser.parse_args()
    if bool(args.source_key) != bool(args.source_version) or args.source_version == 'null':
        parser.error('source-key/source-version must be provided together with a real version')
    aws = session()
    ref = {'key':args.source_key,'version_id':args.source_version} if args.source_key else None
    media = CloudMedia(aws,args.bucket,ref)
    try:
        KeyframeLoop(Claude(aws),media).run(args.video,Path(args.notes).read_text(),args.output)
        media.upload_evidence(args.output)
        status = json.loads((Path(args.output)/'status.json').read_text())
        print(json.dumps({'output':args.output,'s3_prefix':media.prefix,**status},ensure_ascii=False))
        if status['stage'] != 'completed':
            raise SystemExit(2)
    finally:
        media.close()


if __name__ == '__main__':
    main()
