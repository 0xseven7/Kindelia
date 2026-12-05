# CUDA 挖矿准备与启动

这是0xseven7的Kindelia fork，CUDA为可选后端。未设置KINDELIA_GPU_WORKER时保留官方CPU矿工。上游基准32248ddcaccfae9bf53951846a4633050ea6b550；没有改变工作量证明或共识参数。

## 当前准备状态

Windows RTX3070Ti 8GB，CUDA12.4，MSVC2019，WSL Ubuntu20.04已实机编译验证。所有命令从仓库根目录执行：

```powershell
.\mining.ps1 doctor
.\mining.ps1 prepare
```

prepare依次执行环境检查、CUDA及节点构建、4112组独立向量校验、GPU/CPU有限测试出块与原版重放、初始化本地测试配置与钱包、配置边界与过期任务测试。前台生命周期另经mining/test_session.py验证。不会安装服务、改显卡参数或保持挖矿后台运行。

从已有本地测试配置启动（前台，Ctrl+C停止）：

```powershell
.\mining.ps1 run runtime/local/profile.json
```

浏览器：http://127.0.0.1:18420/ 。本地测试链无外部peers，出块没有主网价值承诺。不要并行运行多个prepare或占用同一端口的钱包/节点。本地钱包及完整签名日志必须一起备份，位于runtime/local/；整个runtime/已被Git忽略，严禁上传私钥。

## 公共网络尚缺的条件

尚未核实到正式网络启动常量及官方引导节点；不填造公共网络配置。正式参与前必须：

1. 从官方确认START、LEVEL、peer地址及兼容客户端版本，保存来源链接和核验日期。
2. 同步并重新审查官方版本，重跑prepare。根据实际验证的客户端Git提交设置client_commit。
3. 创建独立runtime/public/profile.json，不能复用测试链数据。kind设为public，start/level为官方整数，http_port/p2p_port为本地端口，data和wallet必须在runtime/内，peers为host:port列表，launch_verified为true（人工核实标记），source为官方仓库证据URL，client_commit为本地已验收的提交。
4. 显式确认网络：`.\mining.ps1 run runtime/public/profile.json --confirm-network START:LEVEL`（用真实值替换）。启动器核对本地链网络、版本与配置；不会自动选主网或把测试参数冒充主网。
5. 检查本机公网UDP可达性与对端同步，确认有效公共链后再评估实际收益。当前仅验证私有测试网，尚无公网组网/算力收益验收。

网络配置是人工核实数据，launch_verified和source字段并非密码学认证。启动器本身不会替你认定公告真伪。缺参数、无节点、未确认网络或客户端版本不符会拒绝启动。无需订阅API、矿池凭据或交易授权。

## 技术与限制

- GPU搜索nonce；worker对命中结果作CPU哈希复核，节点再检查范围、官方难度和job turn。旧任务结果不提交。
- 1个协调线程调用GPU0。sm86为当前编译目标；换显卡须调整build-gpu.ps1并重验。
- 当前每批2^20次哈希启动一次Windows worker，经WSL互操作调用；进程开销显著。约85MH/s是短批次测量，不是节点持续吞吐。没有优化后持续性能承诺。
- 为桌面GPU限制单批最大2^24；没有自动超频、调功耗、开机自启或收益保证。
- 本地错误停止矿工线程并输出错误；节点进程可能仍存活。发生worker错误应Ctrl+C停止并排查，不以节点进程存在认定挖矿健康。
- 首次网络初始化避免snprintf重叠写入；该修复不改变协议。普通CPU路径有独立回归。
- 测试包含过期任务保护、失败worker无结果、配置越界；没有长时间压力、互联网对抗组网、断电恢复或主网测试保证。
- 官方代码版权及许可沿用上游；本fork不额外授予上游未声明的许可。

构建和验收输出都在build/（不提交）；准备状态摘要见READINESS.md。原独立试验目录保留，但后续以本fork为准。
