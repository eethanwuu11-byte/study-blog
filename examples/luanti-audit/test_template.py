"""Offline tests for the embedded Lambda. No SDK, credentials or live resources."""
import datetime as dt
import io
import json
import os
import re
import sys
import types
import unittest
import uuid
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

template = json.loads(Path(__file__).with_name("r6-audit.json").read_text(encoding="utf-8"))
resources = template["Resources"]
function = resources["Classify"]["Properties"]
values = {
    "Game": "i-" + "1" * 17, "Group": "sg-" + "2" * 17, "Nic": "eni-" + "3" * 17,
    "Backup": "example-archive", "Trail": "example-trail", "WorldKey": "maps/save.zip",
    "TestKey": "checks/sample.txt", "RulePrefix": "demo-audit-",
    "P1Alarms": "example-outage,example-storage", "P2Alarms": "example-lag,example-gap",
    "AWS::AccountId": "0" * 12, "AWS::Region": "us-east-1",
    "AWS::StackName": "demo-audit", "AWS::StackId": "mock-stack", "Audit": "mock-table",
}


def resolve(obj):
    """Only the few expressions needed by these fixtures."""
    if isinstance(obj, str):
        return obj
    if "Ref" in obj:
        return values[obj["Ref"]]
    if "Fn::Sub" in obj:
        return re.sub(r"\$\{([^}]+)\}", lambda m: values[m[1]], obj["Fn::Sub"])
    if "Fn::Split" in obj:
        sep, text = obj["Fn::Split"]
        return resolve(text).split(sep)
    sep, lines = obj["Fn::Join"]
    return sep.join(map(resolve, lines))


class AuditTest(unittest.TestCase):
    def setUp(self):
        self.env = {k: resolve(v) for k, v in function["Environment"]["Variables"].items()}
        self.env["AWS_REGION"] = values["AWS::Region"]
        env = patch.dict(os.environ, self.env, clear=True)
        env.start()
        self.addCleanup(env.stop)
        self.fn = types.ModuleType("index")
        exec(compile(resolve(function["Code"]["ZipFile"]), "index.py", "exec"), self.fn.__dict__)

    def event(self, source, kind, detail):
        event = self.fn.example()
        event.update(source="aws." + source, detail=detail)
        event["detail-type"] = kind
        return event

    def api(self, source, name, params):
        return self.event(source, self.fn.API, {
            "eventSource": source + ".amazonaws.com", "eventName": name,
            "eventTime": self.fn.example()["time"], "eventID": str(uuid.uuid4()),
            "awsRegion": self.env["AWS_REGION"], "recipientAccountId": self.env["ACCOUNT"],
            "requestParameters": params,
        })

    def test_resource_scope(self):
        self.assertEqual(len(resources), 16)
        self.assertEqual(template["Outputs"]["Mode"]["Value"], "AUDIT_ONLY")
        for key, spec in template["Parameters"].items():
            self.assertTrue(re.fullmatch(spec["AllowedPattern"], values[key]))
        self.assertFalse(resources["Errors"]["Properties"]["ActionsEnabled"])
        for key in ("Audit", "PrivateLog"):
            self.assertEqual(resources[key]["DeletionPolicy"], "Retain")
            self.assertEqual(resources[key]["UpdateReplacePolicy"], "Retain")

    def test_rules_and_permissions(self):
        rules = [k for k, r in resources.items() if r["Type"] == "AWS::Events::Rule"]
        self.assertEqual(set(rules), {"Host", "Deployment", "Alarms", "Commands", "AuditAPI"})
        for key in rules:
            rule = resources[key]["Properties"]
            self.assertEqual(rule["EventPattern"]["account"], [{"Ref": "AWS::AccountId"}])
            self.assertEqual(rule["EventPattern"]["region"], [{"Ref": "AWS::Region"}])
            self.assertEqual(len(rule["Targets"]), 1)
            self.assertEqual(rule["Targets"][0]["Arn"], {"Fn::GetAtt": ["Classify", "Arn"]})
            self.assertEqual(resources[key + "Allow"]["Properties"], {
                "FunctionName": {"Ref": "Classify"}, "Action": "lambda:InvokeFunction",
                "Principal": "events.amazonaws.com", "SourceAccount": {"Ref": "AWS::AccountId"},
                "SourceArn": {"Fn::GetAtt": [key, "Arn"]},
            })

    def test_writer(self):
        role = resources["Writer"]["Properties"]
        self.assertNotIn("ManagedPolicyArns", role)
        statements = [s for p in role["Policies"] for s in p["PolicyDocument"]["Statement"]]
        self.assertEqual(len(statements), 2)
        self.assertEqual({s["Resource"]["Fn::GetAtt"][0]: set(s["Action"]) for s in statements}, {
            "PrivateLog": {"logs:CreateLogStream", "logs:PutLogEvents"}, "Audit": {"dynamodb:PutItem"},
        })

    def test_self_check(self):
        self.assertEqual(self.fn.handler({"check": "classification"}, None), {
            "level": "P1", "excluded": True, "mode": "AUDIT_ONLY", "published": False,
        })
        self.assertEqual(self.fn.handler(self.fn.example(), None)["status"], "OUT_OF_RANGE")

    def test_target_and_origin(self):
        for key in ("source", "account", "region", "id", "detail-type", "replay-name"):
            self.assertIsNone(self.fn.classify({**self.fn.example(), key: "other"}))
        event = self.fn.example()
        event["detail"]["instance-id"] = "other"
        self.assertIsNone(self.fn.classify(event))

    def test_api_requests(self):
        params = {"instancesSet": {"items": [{"instanceId": values["Game"]}]}}
        event = self.api("ec2", "StopInstances", params)
        self.assertEqual(self.fn.classify(event)["level"], "P1")
        event["detail"]["errorCode"] = "AccessDenied"
        self.assertEqual(self.fn.classify(event)["level"], "P3")
        event["detail"]["errorCode"] = "DryRunOperation"
        self.assertIsNone(self.fn.classify(event))

    def test_alarms(self):
        names = resolve(resources["Alarms"]["Properties"]["EventPattern"]["detail"]["alarmName"])
        self.assertEqual(set(names), set(self.fn.alarms))
        self.assertIn(resolve(resources["Errors"]["Properties"]["AlarmName"]), names)
        for name, level in [("example-lag", "P2"), ("example-storage", "P1"), ("demo-audit-errors", "P1")]:
            event = self.event("cloudwatch", self.fn.CW, {"alarmName": name, "state": {"value": "ALARM"}})
            self.assertIsNone(self.fn.classify(event))
            event["resources"] = ["arn:aws:cloudwatch:{AWS_REGION}:{ACCOUNT}:alarm:".format(**self.env) + name]
            self.assertEqual(self.fn.classify(event)["level"], level)
            event["detail"]["state"]["value"] = "OK"
            self.assertEqual(self.fn.classify(event)["level"], "INFO")

    def test_rule_prefix(self):
        for name, expected in [("demo-audit-host", True), ("other-host", False)]:
            event = self.api("events", "DisableRule", {"name": name})
            self.assertEqual(bool(self.fn.classify(event)), expected)

    def test_backup_versions(self):
        params = {"bucketName": values["Backup"], "key": values["TestKey"]}
        event = self.api("s3", "DeleteObject", params)
        self.assertEqual(self.fn.classify(event)["level"], "P2")
        params["key"] = values["WorldKey"]
        event["detail"]["responseElements"] = {"x-amz-delete-marker": "true"}
        self.assertEqual(self.fn.classify(event)["outcome"], "WORLD_MARKER")
        params["versionId"] = "dummy"
        self.assertEqual(self.fn.classify(event)["outcome"], "VERSION_REVIEW")
        params["bucketName"] = "other"
        self.assertIsNone(self.fn.classify(event))

    def test_session_privacy(self):
        event = self.api("ssm", "StartSession", {"target": values["Game"], "note": "private"})
        event["detail"]["userIdentity"] = {
            "type": "AssumedRole", "arn": "mock/role/" + values["Game"],
            "sessionContext": {"ec2RoleDelivery": "2.0"},
        }
        record = self.fn.classify(event)
        self.assertRegex(record["actor"], r"^MACHINE-[a-f0-9]{16}$")
        for value in (values["Game"], "private", "mock/role"):
            self.assertNotIn(value, json.dumps(record))

    def test_command_and_stack(self):
        command = self.event("ssm", self.fn.SW, {
            "instance-id": values["Game"], "command-id": str(uuid.uuid4()), "status": "Failed",
        })
        self.assertEqual(self.fn.classify(command)["level"], "P2")
        stack = self.event("cloudformation", self.fn.CF, {
            "stack-id": values["AWS::StackId"], "status-details": {"status": "CREATE_COMPLETE"},
        })
        self.assertEqual(self.fn.classify(stack)["signal"], "AuditStack")

    def test_deduplication(self):
        rows = {}

        class Duplicate(Exception):
            response = {"Error": {"Code": "ConditionalCheckFailedException"}}

        def put_item(TableName, Item, ConditionExpression):
            self.assertEqual(TableName, "mock-table")
            self.assertEqual(ConditionExpression, "attribute_not_exists(event_id)")
            key = Item["event_id"]["S"]
            if key in rows:
                raise Duplicate()
            rows[key] = Item

        fake_modules = {
            "boto3": types.SimpleNamespace(client=lambda _: types.SimpleNamespace(put_item=put_item)),
            "botocore.exceptions": types.SimpleNamespace(ClientError=Duplicate),
        }
        event = self.fn.example()
        event["time"] = dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")
        with patch.dict(sys.modules, fake_modules), redirect_stdout(io.StringIO()):
            self.assertEqual(self.fn.handler(event, None)["status"], "RECORDED")
            self.assertEqual(self.fn.handler(event, None)["status"], "DUPLICATE")
        self.assertEqual(len(rows), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
