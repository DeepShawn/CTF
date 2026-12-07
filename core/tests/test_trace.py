import json
import unittest

from ctfkit.registry import all_tools, defaults, run, trace, trace_json


class TestTrace(unittest.TestCase):
    def test_trace_examples_match_normal_results(self):
        for tool in all_tools():
            allowed = tool["traceWhen"]
            if allowed is None:
                continue
            examples = [{**defaults(tool), **example} for example in tool["examples"]]
            examples = [params for params in examples if all(params[key] in values for key, values in allowed.items())]
            self.assertTrue(examples, tool["id"])
            for params in examples:
                with self.subTest(tool=tool["id"], params=params):
                    result = trace(tool["id"], params)
                    self.assertTrue(result["ok"], result)
                    self.assertEqual(result["output"], run(tool["id"], params)["output"])
                    self.assertGreater(len(result["steps"]), 1)
                    self.assertTrue(all(step["algorithm"] and step["variables"] for step in result["steps"]))

    def test_aes_round_states(self):
        params = {"mode": "ECB", "padding": "不填充", "key_format": "十六进制",
                  "key": "000102030405060708090a0b0c0d0e0f", "input_format": "十六进制", "output_format": "十六进制"}
        plaintext = "00112233445566778899aabbccddeeff"
        ciphertext = "69c4e0d86a7b0430d8cdb78070b4c55a"
        encrypted = trace("modern.block", {**params, "text": plaintext, "action": "加密"})
        self.assertTrue(encrypted["ok"], encrypted)
        frames = {step["title"]: step for step in encrypted["steps"]}
        first_round = frames["AES 加密第 1 轮"]
        self.assertEqual(dict(first_round["variables"])["state"], "89 d8 10 e8 85 5a ce 68 2d 18 43 d8 cb 12 8f e4")
        self.assertNotIn("MixColumns", frames["AES 加密第 10 轮"]["algorithm"])
        self.assertEqual(encrypted["output"]["value"], ciphertext)
        decrypted = trace("modern.block", {**params, "text": ciphertext, "action": "解密"})
        self.assertTrue(decrypted["ok"], decrypted)
        self.assertEqual(decrypted["output"]["value"], plaintext)
        self.assertTrue(any("InvMixColumns" in step["algorithm"] for step in decrypted["steps"]))

    def test_long_modular_power(self):
        params = {"text": "65\n65537\n3233", "op": "模幂"}
        result = trace("modern.numtheory", params)
        self.assertTrue(result["ok"], result)
        self.assertTrue(any(step["title"] == "合并其余指数位" for step in result["steps"]))
        self.assertEqual(result["output"], run("modern.numtheory", params)["output"])

    def test_hmac_long_key(self):
        params = {"text": "同一组 UTF-8 字节", "key": "密钥" * 30, "algorithm": "sha512"}
        result = trace("hash.hmac", params)
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["output"], run("hash.hmac", params)["output"])
        self.assertEqual(dict(result["steps"][-1]["variables"])["tag"], repr(result["output"]["value"]))

    def test_mode_and_input_validation(self):
        invalid = trace("classical.caesar", {"text": "abc"})
        self.assertFalse(invalid["ok"])
        self.assertIn("加密 / 解密", invalid["error"])
        self.assertFalse(trace("encoding.base32", {"text": "MY======"})["ok"])
        self.assertFalse(json.loads(trace_json("classical.caesar", '[]'))["ok"])
        self.assertFalse(trace("modern.block", {"text": "abc", "key": "1234"})["ok"])
