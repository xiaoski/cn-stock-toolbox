#!/bin/bash

# cn-stock-toolbox - Shell Alias Installation Script
# Provides convenient command line access for human users

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CNSTK_PATH="$SCRIPT_DIR/scripts/cnstk.py"
ALIAS_NAME="cnstk"

echo "📈 cn-stock-toolbox - Shell Alias Installation"
echo "======================================"

# 检查uv是否可用
if ! command -v uv &> /dev/null; then
    echo "❌ 错误: 未找到uv命令"
    echo "请先安装uv: https://docs.astral.sh/guide/installation/"
    exit 1
fi

# 检查Python脚本是否存在
if [ ! -f "$CNSTK_PATH" ]; then
    echo "❌ 错误: 未找到 $CNSTK_PATH"
    exit 1
fi

# 检测shell类型
SHELL_TYPE=$(basename "$SHELL")
RC_FILE=""

case "$SHELL_TYPE" in
    bash)
        RC_FILE="$HOME/.bashrc"
        ;;
    zsh)
        RC_FILE="$HOME/.zshrc"
        ;;
    *)
        echo "⚠️  未知的shell类型: $SHELL_TYPE"
        echo "请手动添加以下alias到您的shell配置文件:"
        echo ""
        echo "alias $ALIAS_NAME='cd $SCRIPT_DIR && uv run $CNSTK_PATH'"
        echo ""
        exit 0
        ;;
esac

echo "✅ 检测到shell: $SHELL_TYPE"
echo "✅ 配置文件: $RC_FILE"

# 检查alias是否已存在
ALIAS_CMD="alias $ALIAS_NAME='cd $SCRIPT_DIR && uv run $CNSTK_PATH'"

if grep -Fxq "$ALIAS_CMD" "$RC_FILE"; then
    echo "ℹ️  alias '$ALIAS_NAME' 已存在于 $RC_FILE"
else
        # 添加alias到配置文件
        echo "" >> "$RC_FILE"
        echo "# cn-stock-toolbox" >> "$RC_FILE"
        echo "$ALIAS_CMD" >> "$RC_FILE"
        echo "✅ 已添加alias '$ALIAS_NAME' 到 $RC_FILE"
fi

echo ""
echo "🎉 安装完成！"
echo ""
echo "请执行以下命令使alias立即生效:"
echo "  source $RC_FILE"
echo ""
echo "然后您就可以直接使用了:"
echo "  $ALIAS_NAME --help"
echo ""
