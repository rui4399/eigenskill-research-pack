# EigenSkill v1 训练与模型包报告

日期：2026-06-03

## 结论

EigenSkill v1 已在本机 NVIDIA GPU 上完成训练、全量生成评测、merged FP16 导出和 dynamic INT8 CPU 导出。v1 相比 v0 的主要改动是严格 JSON 契约、完整 schema key、弱项样本扩充，以及评测器从字符串比较升级为 JSON 抽取、规范化和 schema 检查。

整体生成评测：1223/1280 exact，overall exact = 95.55%。

最重要的进展：

- `field_extraction` 从 v0 的不稳定槽位抽取提升到 100% exact / 100% JSON valid / 100% schema ok。
- `command_normalization` 从 v0 的部分混淆提升到 100%。
- `json_repair`、`packet_encode`、`sensor_event_triage`、`safety_gate` 继续保持 100%。
- `intent_routing` 为 95.63%，主要把“陪我聊会儿/我有点烦”误路由为 `reminder`。
- `unit_time_normalize` 仍是主要短板：68.75%，失败集中在单位换算输出裸字符串而非完整 JSON。

## 训练设置

- Base model: `HuggingFaceTB/SmolLM2-360M-Instruct`
- 训练方式：LoRA FP16，高精度优先
- 数据：8 skills，每个 skill 800 条 train、160 条 eval
- 总训练样本：6400
- 总 eval 样本：1280
- epoch: 2
- global step: 800
- LoRA rank: 16
- LoRA alpha: 32
- learning rate: 1.6e-4
- max length: 512
- gradient checkpointing: enabled

最终 trainer 指标（checkpoint-800）：

- `eval_loss`: 0.000625839
- `eval_mean_token_accuracy`: 1.0
- `eval_entropy`: 0.005969804
- `eval_runtime`: 122.35s

## 模型产物

| Artifact | Path | Size | 用途 |
| --- | --- | ---: | --- |
| LoRA adapter | `models/eigenskill-smollm2-360m-lora-v1-fp16` | 242.95 MiB | 推荐用于继续训练、快速切换 skill adapter |
| Merged FP16 | `models/eigenskill-smollm2-360m-merged-v1-fp16` | 693.51 MiB | 自包含 HF 模型目录 |
| Dynamic INT8 CPU | `models/eigenskill-smollm2-360m-int8-v1-dynamic` | 528.90 MiB | CPU 侧量化实验，不是 GGUF |

关键文件：

- `models/eigenskill-smollm2-360m-lora-v1-fp16/adapter_model.safetensors`
- `models/eigenskill-smollm2-360m-merged-v1-fp16/model.safetensors`
- `models/eigenskill-smollm2-360m-int8-v1-dynamic/pytorch_model_int8_dynamic_state_dict.pt`
- `outputs/eigenskill_v1_eval.json`
- `outputs/eigenskill_v1_train.log`

## 全量生成评测

| Skill | n | Exact | JSON valid | Schema ok |
| --- | ---: | ---: | ---: | ---: |
| `intent_routing` | 160 | 95.63% | 0.00% | 0.00% |
| `field_extraction` | 160 | 100.00% | 100.00% | 100.00% |
| `packet_encode` | 160 | 100.00% | 100.00% | 100.00% |
| `command_normalization` | 160 | 100.00% | 100.00% | 100.00% |
| `unit_time_normalize` | 160 | 68.75% | 68.75% | 68.75% |
| `safety_gate` | 160 | 100.00% | 0.00% | 0.00% |
| `json_repair` | 160 | 100.00% | 100.00% | 100.00% |
| `sensor_event_triage` | 160 | 100.00% | 0.00% | 0.00% |

说明：label 任务的 `json_valid/schema_ok` 不适用，因此显示为 0。

## 已修复的问题

v0 的主要问题是 JSON 任务学到显著片段，但没有稳定输出完整对象。v1 做了四个改动：

1. JSON prompt 强制“一行完整 JSON，不要解释，不要片段”。
2. `field_extraction` 和 `unit_time_normalize` 使用固定 key schema，缺省值填 `null`。
3. `command_normalization` 增加 on/off/dim/temperature/search/reminder/summarize 多种语义。
4. 评测器先抽取第一个 JSON 对象，再做 canonical JSON 比较和 schema 完整性检查。

## 剩余失败

### `unit_time_normalize`

失败 50/160。典型失败：

```text
input: 2米是多少厘米
gold : {"date":null,"duration_minutes":null,"kind":"unit","time":null,"unit":"cm","value":200}
pred : 2m

input: 1.5kg是多少克，只要结果
gold : {"date":null,"duration_minutes":null,"kind":"unit","time":null,"unit":"g","value":1500}
pred : 1500g

input: 750克是多少千克。
gold : {"date":null,"duration_minutes":null,"kind":"unit","time":null,"unit":"kg","value":0.75}
pred : 750 kilograms is equal to 750000 grams
```

判断：这是“单位换算先验”压过了 JSON 契约，且小模型对 kg/g 方向有语义错误。v2 应把单位换算拆成专门 skill，加入大量反例，并用 constrained decoding 或轻量 schema validator 重试。

### `intent_routing`

失败 7/160。主要把陪聊/烦躁类输入误判为 `reminder`。v2 应把情绪陪聊类 chat 样本扩充，增加“不是提醒”的 hard negative。

## 推荐下一步

1. 先把 v1 作为展示包：强调“结构化 skill 微模型 MVP”，不要宣称已证明 EigenSkill 不变子空间。
2. 做 v2 小修：只针对 `unit_time_normalize` 和 `intent_routing`，不重训全部也可以。
3. 在 C++ 侧接入 schema validator：JSON 任务非 JSON 或 key 不全时，触发一次短 prompt retry。
4. 给 `unit_time_normalize` 做 deterministic parser baseline，和模型输出组合成 hybrid skill。
5. 后续再做 GGUF/RKNN/ONNX 导出，不要现在上 INT4/1-bit。

## 复现命令

```bash
bash train_python/run_wsl_train_v1.sh
```

单独评测：

```bash
python3 train_python/eval_skills.py \
  --model HuggingFaceTB/SmolLM2-360M-Instruct \
  --adapter models/eigenskill-smollm2-360m-lora-v1-fp16 \
  --data data_eval/eigenskill_v1/eval.jsonl \
  --out outputs/eigenskill_v1_eval.json \
  --max-new-tokens 160
```

## Notion 状态

本轮已经执行 `codex mcp login notion` 并显示登录成功，但当前 Codex 会话没有热加载 Notion 写入工具。报告已生成在本地；重启/刷新 Codex 后，可直接将 `outputs/EigenSkill-v1-Notion-Summary.md` 写入 Notion。
