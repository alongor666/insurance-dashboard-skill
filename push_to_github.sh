#!/bin/bash
# 本地推送到 GitHub 的快速脚本

echo "🚀 Insurance Dashboard Skill - GitHub 推送脚本"
echo "=============================================="
echo ""

# 检查是否在正确的目录
if [ ! -f "SKILL.md" ]; then
    echo "❌ 错误: 请在 insurance-dashboard 目录中运行此脚本"
    exit 1
fi

# 检查 Git 配置
echo "📋 检查 Git 配置..."
git config user.name > /dev/null 2>&1
if [ $? -ne 0 ]; then
    echo "⚙️  配置 Git 用户信息..."
    git config user.name "Alongor"
    git config user.email "alongor666@users.noreply.github.com"
fi

# 显示当前状态
echo ""
echo "📊 当前 Git 状态:"
git status

echo ""
echo "📦 准备推送到: https://github.com/alongor666/insurance-dashboard-skill.git"
echo ""

# 询问是否继续
read -p "是否继续推送？(y/n) " -n 1 -r
echo ""

if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo ""
    echo "🔐 请输入你的 GitHub 凭证:"
    echo "   用户名: alongor666"
    echo "   密码: <Personal Access Token>"
    echo ""
    
    git push -u origin main
    
    if [ $? -eq 0 ]; then
        echo ""
        echo "✅ 推送成功！"
        echo "🌐 访问仓库: https://github.com/alongor666/insurance-dashboard-skill"
        echo ""
        echo "📝 后续步骤:"
        echo "   1. 添加项目描述和 Topics"
        echo "   2. 创建 Release (v2.0.0)"
        echo "   3. 设置 GitHub Pages (可选)"
    else
        echo ""
        echo "❌ 推送失败"
        echo "💡 请检查:"
        echo "   - Personal Access Token 是否正确"
        echo "   - 网络连接是否正常"
        echo "   - 仓库权限是否充足"
        echo ""
        echo "📖 详细说明请查看: PUSH_TO_GITHUB.md"
    fi
else
    echo "取消推送"
fi
