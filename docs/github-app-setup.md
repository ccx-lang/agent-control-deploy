# GitHub App 配置

每个协作角色对应一个 GitHub App。[github_app.py](../.github/agent-control/github_app.py) 用私钥换取令牌，使角色的操作在 GitHub 上显示为该 App 的 Bot。协作流程见 [GitHub 协作配置](github-collaboration.md)。

## 开始之前

- 用你平时的 GitHub 个人账号操作。组织没有单独的登录，只要你的账号是组织的 Owner 即可。
- 每个角色一个 App，共三个，依次按[第一次创建](#第一次创建-app)完成。App 已经有了，只想多用一个仓库时，直接看[给已有的 App 增加仓库](#给已有的-app-增加仓库)。
- 下文的 `ORG` 是组织名。App 建在个人账号下时，从个人的 **Settings** 进入同名菜单。

## 第一次创建 App

1. 打开 `https://github.com/organizations/ORG/settings/apps/new`。也可以从头像菜单进入 **Your organizations**，点组织旁的 **Settings**，再选 **Developer settings → GitHub Apps → New GitHub App**。
2. 填写下面几项，其他保持默认。

   | 项目 | 填写 |
   | --- | --- |
   | GitHub App name | 例如 `myorg-agent-lead`。名称在整个 GitHub 中不能重复，最长 34 个字符 |
   | Homepage URL | 你的仓库地址 |
   | Webhook 的 **Active** | 取消勾选。需要推送唤醒时，以后按[可选的 Webhook 唤醒](#可选的-webhook-唤醒)启用 |
   | Repository permissions | 按[权限表](#各角色的权限)设置该角色的权限 |
   | Where can this GitHub App be installed? | **Only on this account** |

3. 点 **Create GitHub App**。在打开的设置页记下 **Client ID**，以及页面地址末尾的 App 名称（slug）。
4. 在左侧选 **Credentials → Key pairs**，点 **New key**。浏览器会下载一个 `.pem` 文件，这就是私钥，按[保存私钥](#保存私钥)处理。
5. 在左侧选 **Install App**，点组织旁的 **Install**，选 **Only select repositories**，选中目标仓库，再点 **Install**。
6. 把 Client ID 和 slug 填入 [apps.json](../.github/agent-control/apps.json) 中对应的角色。它们可以提交。脚本从当前检出的 Git `origin` 取得目标仓库。[选择目标仓库](github-collaboration.md#选择目标仓库)

三个 App 都完成后，[检查配置](#检查配置)。GitHub 的说明见[注册 App](https://docs.github.com/en/apps/creating-github-apps/registering-a-github-app/registering-a-github-app)、[安装自己的 App](https://docs.github.com/en/apps/using-github-apps/installing-your-own-github-app)和[管理私钥](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/managing-private-keys-for-github-apps)。

### 各角色的权限

创建页的 **Permissions → Repository permissions** 中，每项权限有一个下拉框，可选 **No access**、**Read-only** 或 **Read and write**。展开后按下表设置，标为“可选”的可以不设。**Organization permissions** 和 **Account permissions** 都不用设置。

| 创建页的字段 | 主管 | 实现者 | 审核者 | 用途 |
| --- | --- | --- | --- | --- |
| Contents | Read and write | Read and write | Read-only | 读取代码，推送和删除分支，合并 PR |
| Issues | Read and write | Read and write | Read-only | 读取事项，写评论，更换标签 |
| Pull requests | Read and write | Read and write | Read and write | 开 PR，提交审核，解决线程 |
| Checks | Read-only | 可选 | 可选 | 合并前核对检查结果 |
| Commit statuses | Read-only | 可选 | 可选 | 合并前核对提交状态 |
| Metadata | Read-only | Read-only | Read-only | GitHub 自动选中，不能取消 |
| Actions、Discussions、Merge queues | 可选 | 可选 | 可选 | 现有流程不使用 |
| Workflows | 可选 | 可选 | 可选 | 推送或合并 `.github/workflows/` 中的改动时需要 Read and write |

公开仓库允许任何人读取，缺少只读权限时也可能正常工作，换成私有仓库才会返回 403 或 404，所以请按表设置。

审核者没有 Contents 写权限，所以不能推送或合并。GitHub 只把有写权限者的批准计入分支规则要求的批准数，因此现在由主管核对审核结论，不要直接为 `main` 启用必需批准。

安装后的 **Configure** 页面用另一种写法列出权限。下面是必需的部分，加了可选权限时会多出几项：

| 角色 | 安装页应显示的权限 |
| --- | --- |
| 主管 | Read access to checks, commit statuses, and metadata；Read and write access to code, issues, and pull requests |
| 实现者 | Read access to metadata；Read and write access to code, issues, and pull requests |
| 审核者 | Read access to code, issues, and metadata；Read and write access to pull requests |

其中 `code` 就是创建页的 **Contents**，其余名称相同，排列顺序可能不同。各接口需要的权限见 [GitHub 的权限对照表](https://docs.github.com/en/rest/authentication/permissions-required-for-github-apps)。

已有的 App 在 **Developer settings → GitHub Apps → Edit → Permissions & events** 修改权限。增加的权限还要由组织 Owner 到安装页批准，才会生效。

## 给已有的 App 增加仓库

不需要重新创建 App，也不用换私钥。对每个 App 做一次：

1. 打开 `https://github.com/organizations/ORG/settings/installations`。也可以从组织的 **Settings** 进入 **Third-party Access → GitHub Apps**。
2. 点 App 旁的 **Configure**。
3. 在 **Repository access** 保持 **Only select repositories**，从 **Select repositories** 选中新仓库。**不要移除列表中原有的仓库**，否则正在使用它们的角色会立即失去权限。
4. 点 **Save**，再[检查配置](#检查配置)。

上述网页流程可用默认的组织 Owner 登录完成。演练中，使用 `gh auth login` 的现有登录调用增加仓库的 API 返回 403。该 API 另有仓库管理与安装范围权限要求。[修改仓库范围](https://docs.github.com/en/apps/using-github-apps/reviewing-and-modifying-installed-github-apps) · [增加仓库 API](https://docs.github.com/en/rest/apps/installations#add-a-repository-to-an-app-installation)

## 保存私钥

私钥放在仓库外的 `~/.config/ccx-agent/`，其他目录用 `AGENT_CONTROL_KEYS` 指定。每个 App 只留一个，文件名以 App 的 slug 开头，后面紧跟一个点，例如 `myorg-agent-lead.private-key.pem`。

```sh
mkdir -p ~/.config/ccx-agent
mv ~/Downloads/myorg-agent-lead.*.pem ~/.config/ccx-agent/
chmod 700 ~/.config/ccx-agent
chmod 600 ~/.config/ccx-agent/*.pem
```

私钥等同于 App 的密码，不要提交、发送或贴进会话。丢失或泄露时，在 **Credentials → Key pairs** 生成新的，再删除旧的，本机的旧文件也要删除。

各角色在不同机器上运行时，每台机器只放该角色的私钥。放在同一账号下的会话都能读到全部私钥，这时角色分工靠约定，不是安全隔离。

## 检查配置

从目标仓库的检出中运行。命令使用本地 Git `origin` 和 `apps.json` 的角色身份。

```sh
for role in lead implementer reviewer; do
  python3 .github/agent-control/github_app.py "$role" \
    gh api installation/repositories --jq '.repositories[].full_name'
done
```

每个角色各输出一行与 Git `origin` 对应的 `OWNER/REPO`，表示私钥、Client ID 和安装都正确。出错时按[排错表](#直接使用-app-身份)处理。这个检查不涉及各项权限，缺少权限时，相应操作会返回 403。

## 在会话中使用角色

照平时的方式打开 Claude Code 或 Codex 会话，再让它担任一个角色，例如：

> 你是本仓库的实现者。按 `docs/github-collaboration.md` 工作，并启动监听。

会话的登录账号与 GitHub 角色无关。角色通过 [act.py](../.github/agent-control/act.py) 改动 GitHub，它总是使用该角色的 App，不会使用本机登录的个人账号。直接运行的 `gh` 和 `git push` 仍是个人账号，角色不用它们改动 GitHub，程序不会阻止。

## 直接使用 App 身份

`act.py` 没有的操作，用 `github_app.py` 以某个角色运行 `gh` 或 `git`：

```sh
app=.github/agent-control/github_app.py
python3 $app lead gh api graphql -f query='{viewer{login}}'   # 应显示配置中的主管 App 登录名
python3 $app implementer git push origin feat/topic
```

每次运行都换取一个只限目标仓库、一小时有效的安装令牌，通过环境变量交给命令，不打印也不保存。`gh` 不需要登录。换取令牌失败时命令不会运行，也不会改用个人账号。`git` 的 SSH 远端地址会自动改走 HTTPS。提交的作者仍取自 Git 配置，只有推送者是 App。

| 现象 | 处理 |
| --- | --- |
| `Git origin` 地址错误或 `AGENT_CONTROL_REPO disagrees` | 核对当前检出的 `origin`。SSH 主机别名换成 `github.com` 的标准地址，去掉冲突的旧环境设置。地址格式见[选择目标仓库](github-collaboration.md#选择目标仓库) |
| `expected one ... found 0` 或 `found 2` | 核对私钥的目录、文件名和数量 |
| 返回 401 | Client ID 与私钥不对应，或本机时间不准 |
| 返回 404 | App 没有安装到目标仓库，按[增加仓库](#给已有的-app-增加仓库)处理 |
| 返回 403 `Resource not accessible by integration` | App 缺少该项权限，或安装后没有批准新权限。这也是越权操作被拒绝时的正常结果 |

## 可选的 Webhook 唤醒

没有运行 `webhook.py` 的机器每 60 秒查询 GitHub，无需准备 Webhook Secret。启停接收器时，正在运行的角色监听可以继续工作。每个 App 有一个 Webhook 地址。角色分布在不同机器时，各机器选本机角色的 App，配置自己的 Secret 和隧道地址。所有角色在同一台机器时，只配置一个 App。

1. 在运行 Webhook 接收器的机器执行下列命令。命令把 32 个随机字节编码成十六进制字符串，直接保存为私钥目录里的 `webhook.secret`，文件权限为 `600`。如果文件已存在，命令报错并保留原文件。若文件为空，删除该空文件后重新执行。[OpenSSL 随机数命令](https://docs.openssl.org/3.5/man1/openssl-rand/)

   ```sh
   key_dir="${AGENT_CONTROL_KEYS:-$HOME/.config/ccx-agent}"
   (umask 077; set -C; mkdir -p "$key_dir" && openssl rand -hex 32 > "$key_dir/webhook.secret")
   ```

2. 在两个终端分别启动接收器与 HTTPS 隧道。把 `YOUR-DOMAIN` 换成实际隧道域名。从同一项目的检出启动接收器和角色监听。

   ```sh
   python3 -B .github/agent-control/webhook.py
   ```

   ```sh
   ngrok http 8080 --url https://YOUR-DOMAIN
   ```

3. 在为本机选定的 App 上启用 Webhook。把 **Webhook URL** 设为 `https://YOUR-DOMAIN/webhook`，**Content type** 设为 `application/json`。在本机编辑器打开刚生成的 `webhook.secret`，复制十六进制字符串本身并粘贴到 App 的 **Secret** 字段。主管或实现者 App 订阅 **Issues**、**Pull request**、**Pull request review**。审核者 App 订阅 **Pull request** 和 **Pull request review** 即可。保存后在 **Recent deliveries** 检查 `ping` 是否返回 `204`。 [创建 Webhook](https://docs.github.com/en/webhooks/using-webhooks/creating-webhooks) · [验证投递签名](https://docs.github.com/en/webhooks/using-webhooks/validating-webhook-deliveries)

接收器绑定 `127.0.0.1:8080`，限制请求体为 1 MiB、读取时间为 5 秒。有效投递通过本地信号唤醒同一用户、同一仓库的角色监听。GitHub 不会自动重投失败的投递，监听仍按 60 秒查询兜底。 [运行进程与唤醒流程](github-collaboration.md#webhook-与定时查询) · [失败投递处理](https://docs.github.com/en/webhooks/using-webhooks/handling-failed-webhook-deliveries)
