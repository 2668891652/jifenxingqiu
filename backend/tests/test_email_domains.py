"""注册邮箱域名限制测试。"""

import sys
from pathlib import Path

_BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

import unittest

from app.core.email import (
    MAINSTREAM_EMAIL_DOMAINS,
    is_mainstream_email,
    normalize_email,
    require_mainstream_email,
)
from app.core.errors import BizError, ErrCode

class EmailDomainTestCase(unittest.TestCase):
    def test_accepts_mainstream_domains(self):
        accepted = [
            "user@qq.com",
            "user@foxmail.com",
            "user@163.com",
            "user@126.com",
            "user@yeah.net",
            "user@gmail.com",
            "user@outlook.com",
            "user@hotmail.com",
            "user@icloud.com",
            "user@139.com",
            "user@189.cn",
            "user@sina.com",
            "user@sohu.com",
            "user@aliyun.com",
        ]
        for email in accepted:
            with self.subTest(email=email):
                self.assertTrue(is_mainstream_email(email))
                self.assertEqual(require_mainstream_email(email), email)
        self.assertIn("qq.com", MAINSTREAM_EMAIL_DOMAINS)
        self.assertEqual(require_mainstream_email("  User@QQ.COM "), "user@qq.com")

    def test_rejects_non_mainstream_domains(self):
        rejected = [
            "user@example.com",
            "user@dingtalk.com",
            "user@euploading.com",
            "user@custom-domain.cn",
            "user@gmail.com.evil.com",
            "user@notqq.com",
            "user@qq.com.cn",
        ]
        for email in rejected:
            with self.subTest(email=email):
                self.assertFalse(is_mainstream_email(email))
                with self.assertRaises(BizError) as ctx:
                    require_mainstream_email(email)
                self.assertEqual(ctx.exception.code, ErrCode.PARAM_ERROR)
                self.assertIn("主流邮箱", ctx.exception.message)

    def test_rejects_malformed_email(self):
        for email in ("", "not-an-email", "user@", "@qq.com", "user@qq"):
            with self.subTest(email=email):
                self.assertFalse(is_mainstream_email(email))
                with self.assertRaises(BizError) as ctx:
                    require_mainstream_email(email)
                self.assertEqual(ctx.exception.code, ErrCode.PARAM_ERROR)
        self.assertEqual(normalize_email(" User@163.COM "), "user@163.com")

if __name__ == "__main__":
    unittest.main(verbosity=2)
