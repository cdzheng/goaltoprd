#!/usr/bin/env python3
"""
Validate Goal-to-PRD demo templates.

Checks every template for required files, required scaffold placeholders,
mojibake markers, and a minimal render path through generate_demo.py.
"""

import json
import sys
from pathlib import Path

import generate_demo


SCRIPT_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = SCRIPT_DIR / "templates"


def smoke_config(template_id):
    return {
        "projectName": f"Template Smoke {template_id}",
        "platform": "Web",
        "businessType": "模板自检",
        "description": "模板生成自检配置",
        "template": template_id,
        "pages": [
            {
                "id": "dashboard",
                "label": "工作台",
                "icon": "dashboard",
                "title": "模板自检工作台",
                "sections": [
                    {
                        "type": "stat-cards",
                        "columns": 2,
                        "cards": [
                            {"label": "页面数", "value": "1", "sub": "smoke"},
                            {"label": "状态", "value": "OK", "sub": "rendered"},
                        ],
                    },
                    {
                        "type": "data-table",
                        "id": "smoke_table",
                        "searchable": True,
                        "sortable": True,
                        "columns": ["名称", "状态"],
                        "rows": [["模板", "正常"]],
                    },
                    {
                        "type": "form",
                        "title": "提交测试",
                        "submitText": "提交",
                        "fields": [
                            {
                                "type": "text",
                                "label": "名称",
                                "name": "name",
                                "placeholder": "请输入名称",
                            }
                        ],
                    },
                ],
            }
        ],
    }


def main():
    errors = []
    index = generate_demo.load_template_index()

    for template_id, template_info in index.get("templates", {}).items():
        files = generate_demo.load_template(template_id)
        template_errors = generate_demo.validate_template_files(template_id, files)
        errors.extend(template_errors)

        if template_errors:
            continue

        config = smoke_config(template_id)
        pages = config["pages"]
        html = generate_demo.assemble_html(config, template_id, template_info, files, pages)
        errors.extend(
            f"{template_id}: {error}"
            for error in generate_demo.validate_output_html(html, pages)
        )

    if errors:
        print("Template validation failed:", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        sys.exit(1)

    print("template_validation_passed")


if __name__ == "__main__":
    main()
