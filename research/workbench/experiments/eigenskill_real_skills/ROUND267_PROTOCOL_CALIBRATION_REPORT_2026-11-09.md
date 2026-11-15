# R267：提交接口校准实验

本轮使用16道作者新编校准候选题，四个暂定领域各4题；未经独立语义审核。测试不提供给模型，但向研究者公开，不是外部私有基准。

两接口改变了提交指令，因此差异不能解释为纯格式因果效应。本轮没有加载 Skills，不检验 Skill 收益。无训练、量化、权重编辑或激活干预。

执行成功在此专指隔离环境中成功导入 solution.py；功能成功要求全部验收断言通过。执行入口表示已调用隔离执行器。格式有效包括静态政策检查。所有比例均使用全部16题为分母。

|模型|接口|格式有效|进入执行|成功导入|验收通过|生成预算耗尽|
|---|---|---:|---:|---:|---:|---:|
|Qwen3.5-0.8B|strict|14/16|14/16|13/16|6/16|1/16|
|Qwen3.5-0.8B|canonical|8/16|8/16|8/16|4/16|1/16|
|OLMo-2-0425-1B-Instruct|strict|6/16|6/16|6/16|2/16|0/16|
|OLMo-2-0425-1B-Instruct|canonical|15/16|15/16|15/16|3/16|0/16|

## 结果解读

- Qwen3.5-0.8B：进入执行 14/16 → 8/16；验收通过 6/16 → 4/16。接口增益与功能收益分别报告，不能把执行率改善等同于任务能力提高。
  Canonical拒绝中，原始全文可被Python AST解析的有7条；这只是只读语法诊断，不追加执行、不改冻结分数。
- OLMo-2-0425-1B-Instruct：进入执行 6/16 → 15/16；验收通过 2/16 → 3/16。接口增益与功能收益分别报告，不能把执行率改善等同于任务能力提高。
  Canonical拒绝中，原始全文可被Python AST解析的有0条；这只是只读语法诊断，不追加执行、不改冻结分数。

目前不根据16题选择最终接口，也不宣称已通过跨场景可测量性门槛。下一批必须考虑Canonical接纳集合未包含原始源码这一设计限制；若修改，应另立协议版本并在新任务上冻结验证。

## 配对转换

{
  "Qwen3.5-0.8B": {
    "metrics": {
      "strict": {
        "format_valid": 14,
        "execution_entered": 14,
        "execution_success": 13,
        "hidden_pass": 6,
        "budget_reached": 1
      },
      "canonical": {
        "format_valid": 8,
        "execution_entered": 8,
        "execution_success": 8,
        "hidden_pass": 4,
        "budget_reached": 1
      }
    },
    "paired_hidden_transitions": {
      "1->1": 2,
      "1->0": 4,
      "0->0": 8,
      "0->1": 2
    },
    "domain_hidden_success_out_of_four": {
      "debugging": {
        "strict": 3,
        "canonical": 3
      },
      "mcp": {
        "strict": 0,
        "canonical": 1
      },
      "property": {
        "strict": 2,
        "canonical": 0
      },
      "verification": {
        "strict": 1,
        "canonical": 0
      }
    },
    "canonical_rejected_outputs_raw_ast_parseable": 7,
    "records": 32,
    "prompt_tokens_range": [
      68,
      91
    ]
  },
  "OLMo-2-0425-1B-Instruct": {
    "metrics": {
      "strict": {
        "format_valid": 6,
        "execution_entered": 6,
        "execution_success": 6,
        "hidden_pass": 2,
        "budget_reached": 0
      },
      "canonical": {
        "format_valid": 15,
        "execution_entered": 15,
        "execution_success": 15,
        "hidden_pass": 3,
        "budget_reached": 0
      }
    },
    "paired_hidden_transitions": {
      "0->1": 2,
      "0->0": 12,
      "1->1": 1,
      "1->0": 1
    },
    "domain_hidden_success_out_of_four": {
      "debugging": {
        "strict": 2,
        "canonical": 2
      },
      "mcp": {
        "strict": 0,
        "canonical": 1
      },
      "property": {
        "strict": 0,
        "canonical": 0
      },
      "verification": {
        "strict": 0,
        "canonical": 0
      }
    },
    "canonical_rejected_outputs_raw_ast_parseable": 0,
    "records": 32,
    "prompt_tokens_range": [
      73,
      97
    ]
  }
}

## 证据边界与下一步

这是接口可测量性校准，不是确证性独立复现。16题简单函数题不能代表复杂项目修复；四个领域标签也不代表已证明需要对应 Skill。不会把两接口或同题重复视为独立语义样本。

下一步先由两名独立、对模型结果盲法的审核者审核任务语义与任务–Skill 关系。现有90题保留开发集属性。接口必须在新验证批次之前固定，不根据新测试表现修改提取器。若简单题接近满分，应使用独立的中等难度项目任务重新校准，避免天花板效应；若功能成功仍近零，则继续排查可测量性，不扩大旧矩阵。

Canonical 只确定性提取恰好一个完整 Python 围栏，允许围栏外解释；不修复语法，不选择多个代码块。Strict沿用原始源代码/单完整围栏规则。二者共用静态限制和现有 Linux 命名空间执行器；执行器不是安全认证。

R251成绩保持冻结。旧780条 OLMo 输出的只读诊断复核为：5条曾进入执行，578条单围栏语法可解析且有围栏外文字，114条单围栏语法错误，83条其他。语法有效不代表安全或功能正确。

v1清单来自首次依赖失败前的草稿，仅保留追溯；本轮实际使用v2。原始输出、生成token、完整提示、预算、清单SHA及生成计数均保存在 outputs 中。
