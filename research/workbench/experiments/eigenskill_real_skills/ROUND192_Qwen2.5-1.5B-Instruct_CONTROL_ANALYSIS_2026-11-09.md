# R192：显式控制条件的任务配对分析

模型：Qwen2.5-1.5B-Instruct。仅在R191的220条完整输入、输出解码及隔离评分重放审计通过后生成。22个公开开发任务，每任务10条件；220不是独立样本数。

| 条件 | 成功/22 | 进入执行 | 格式或静态拒绝 | 功能失败 | 输出预算耗尽 |
|---|---:|---:|---:|---:|---:|
| none | 1 | 17 | 5 | 16 | 0 |
| format-control | 2 | 15 | 7 | 13 | 0 |
| systematic-debugging | 2 | 10 | 12 | 8 | 0 |
| verification-before-completion | 2 | 11 | 11 | 9 | 0 |
| property-based-testing | 2 | 16 | 6 | 14 | 0 |
| mcp-builder | 3 | 13 | 9 | 10 | 0 |
| structure-control:systematic-debugging | 1 | 16 | 6 | 15 | 1 |
| structure-control:verification-before-completion | 2 | 14 | 8 | 12 | 0 |
| structure-control:property-based-testing | 2 | 14 | 8 | 12 | 0 |
| structure-control:mcp-builder | 1 | 16 | 6 | 15 | 0 |

| 配对比较 | 净变化pp | 修复/退步 | 任务Bootstrap区间pp |
|---|---:|---:|---|
| format-control minus none | 4.5 | 1/0 | [0.0, 13.6] |
| systematic-debugging minus none | 4.5 | 1/0 | [0.0, 13.6] |
| verification-before-completion minus none | 4.5 | 1/0 | [0.0, 13.6] |
| property-based-testing minus none | 4.5 | 2/1 | [-9.1, 18.2] |
| mcp-builder minus none | 9.1 | 2/0 | [0.0, 22.7] |
| structure-control:systematic-debugging minus none | 0.0 | 0/0 | [0.0, 0.0] |
| structure-control:verification-before-completion minus none | 4.5 | 1/0 | [0.0, 13.6] |
| structure-control:property-based-testing minus none | 4.5 | 1/0 | [0.0, 13.6] |
| structure-control:mcp-builder minus none | 0.0 | 0/0 | [0.0, 0.0] |
| systematic-debugging minus format-control | 0.0 | 1/1 | [-13.6, 13.6] |
| verification-before-completion minus format-control | 0.0 | 0/0 | [0.0, 0.0] |
| property-based-testing minus format-control | 0.0 | 2/2 | [-18.2, 18.2] |
| mcp-builder minus format-control | 4.5 | 2/1 | [-9.1, 18.2] |
| systematic-debugging minus structure-control:systematic-debugging | 4.5 | 1/0 | [0.0, 13.6] |
| verification-before-completion minus structure-control:verification-before-completion | 0.0 | 1/1 | [-13.6, 13.6] |
| property-based-testing minus structure-control:property-based-testing | 0.0 | 2/2 | [-18.2, 18.2] |
| mcp-builder minus structure-control:mcp-builder | 9.1 | 2/0 | [0.0, 22.7] |
| systematic-debugging minus verification-before-completion | 0.0 | 1/1 | [-13.6, 13.6] |
| systematic-debugging minus property-based-testing | 0.0 | 2/2 | [-18.2, 18.2] |
| systematic-debugging minus mcp-builder | -4.5 | 0/1 | [-13.6, 0.0] |
| verification-before-completion minus property-based-testing | 0.0 | 2/2 | [-18.2, 18.2] |
| verification-before-completion minus mcp-builder | -4.5 | 1/2 | [-18.2, 9.1] |
| property-based-testing minus mcp-builder | -4.5 | 1/2 | [-18.2, 9.1] |

全部比较为探索性描述，未进行多重比较后的确证检验。零观测变化产生的零宽区间不能证明总体无效。结构控制非token等长；跨域Skill未独立审核，不能自动称为Wrong。功能低分必须结合格式拒绝和预算耗尽解释。逐题配对、错误类型、输入输出token总量与原始文件哈希见同名JSON。
