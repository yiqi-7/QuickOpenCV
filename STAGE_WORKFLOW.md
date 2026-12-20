# 分阶段学习与 GitHub 留档

五个阶段对应课程周次，每个阶段都从当前学习整合分支创建独立分支。课程文件、`work/dNN/notes.md` 和经过检查的结果说明可以在阶段分支中提交；`runs/`、生成的 demo 图片、私有数据、模型和本机配置默认忽略。

| 阶段 | 课程 | 分支 |
|---|---|---|
| 1 | D01-D05 传统检测 | `stage/01-foundation` |
| 2 | D06-D10 标定与坐标 | `stage/02-calibration` |
| 3 | D11-D15 轨面定位 | `stage/03-localization` |
| 4 | D16-D20 判定与部署 | `stage/04-decision` |
| 5 | D21-D25 同步与交付 | `stage/05-delivery` |

## 每个阶段的操作

在仓库根目录执行：

```powershell
python lab.py stage list
python lab.py stage create 1

# 学习并记录 D01-D05
python lab.py start 01
python lab.py run 01 --ref
python lab.py check 01 --ref
# 编辑 work/d01/task.cpp 和 work/d01/notes.md

python lab.py stage status
python lab.py stage commit 1 -m "stage 01: record D01 progress"
python lab.py stage push 1
```

`stage create N` 会切换到 `stage/NN-...`，已存在时只切换，不覆盖未提交改动。`stage commit N` 会先显示正常 Git 提交流程；提交前仍应运行 `git diff --cached --check` 并确认没有私有文件。`stage push N` 使用本地配置中的 `origin`，没有 `origin` 时使用 `upstream`。

## 结束阶段并合回学习整合分支

```powershell
git switch feature/railvisionlab-learning
git pull --ff-only upstream feature/railvisionlab-learning
git merge --no-ff stage/01-foundation -m "merge stage 01 foundation"
git push upstream feature/railvisionlab-learning
```

下一阶段从更新后的 `feature/railvisionlab-learning` 创建。阶段分支保留过程，整合分支记录已合入的学习成果。不要强制推送已经共享的阶段分支。

## 远程认证

本仓库不保存 PAT，也不把令牌放进 remote URL。推荐使用 GitHub CLI 登录后的 Git 凭据助手：

```powershell
gh auth status
gh auth setup-git
git config --local credential.helper "!gh auth git-credential"
```

如果 GitHub 上的分支不存在，第一次 `stage push N` 会创建它。推送后可在 GitHub 分支页核对提交。建议每个阶段只推送能解释的提交，并在提交说明中标明 `DEMO`、`FIXTURE`、`REPLAY` 或 `NOT_RUN` 的证据边界。
