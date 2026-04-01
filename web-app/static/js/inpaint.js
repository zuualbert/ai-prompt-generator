// -*- coding: utf-8 -*-
/**
 * Inpaint 图片优化模块
 * Canvas 标注交互 + API 调用
 */

// ==================== 状态变量 ====================
let inpaintCanvas = null;
let inpaintMaskCanvas = null;
let inpaintCtx = null;
let inpaintMaskCtx = null;
let originalImage = null;
let originalImageBase64 = null;
let isDrawing = false;
let brushSize = 30;
let sdConnected = false;

// 问题类型选项
const PROBLEM_SUBTYPES = {
    anatomy: [
        { value: 'hand', label: '手/手指' },
        { value: 'face', label: '面部' },
        { value: 'body', label: '身体' },
        { value: 'arm', label: '手臂' },
        { value: 'leg', label: '腿部' },
        { value: 'general', label: '通用修复' }
    ],
    background: [
        { value: 'person', label: '多余人物' },
        { value: 'object', label: '多余物体' },
        { value: 'text', label: '文字/水印' },
        { value: 'general', label: '通用背景' }
    ],
    lighting: [
        { value: 'artifact', label: '光斑/光点' },
        { value: 'glare', label: '过曝/反光' },
        { value: 'shadow', label: '阴影问题' },
        { value: 'general', label: '通用光线' }
    ],
    artifact: [
        { value: 'watermark', label: '水印' },
        { value: 'noise', label: '噪点' },
        { value: 'blur', label: '模糊' },
        { value: 'distortion', label: '变形' },
        { value: 'general', label: '通用瑕疵' }
    ]
};

// ==================== 初始化 ====================

function initInpaint() {
    // 初始化 Canvas 引用
    inpaintCanvas = document.getElementById('inpaintCanvas');
    inpaintMaskCanvas = document.getElementById('inpaintMaskCanvas');

    if (inpaintCanvas) {
        inpaintCtx = inpaintCanvas.getContext('2d');
        inpaintMaskCtx = inpaintMaskCanvas.getContext('2d');
    }

    // 绑定事件
    const fileInput = document.getElementById('inpaintFile');
    if (fileInput) {
        fileInput.addEventListener('change', handleImageUpload);
    }

    const brushSizeInput = document.getElementById('brushSize');
    if (brushSizeInput) {
        brushSizeInput.addEventListener('input', (e) => {
            brushSize = parseInt(e.target.value);
            document.getElementById('brushSizeValue').textContent = brushSize;
        });
    }

    // 粘贴事件
    document.addEventListener('paste', handlePaste);

    // 初始化问题类型选项
    onProblemTypeChange();

    // 检查 SD WebUI 状态
    checkSDStatus();
}

// ==================== SD WebUI 状态检查 ====================

async function checkSDStatus() {
    const statusEl = document.getElementById('inpaintStatus');
    if (!statusEl) return;

    try {
        const response = await fetch('/api/sd/status');
        const data = await response.json();

        sdConnected = data.connected;

        const indicator = statusEl.querySelector('.status-indicator');
        const text = statusEl.querySelector('.status-text');

        if (sdConnected) {
            indicator.className = 'status-indicator connected';
            text.textContent = `SD WebUI 已连接 (${data.current_model || '模型未知'})`;
            statusEl.className = 'inpaint-status connected';
        } else {
            indicator.className = 'status-indicator disconnected';
            text.textContent = 'SD WebUI 未连接，请启动服务';
            statusEl.className = 'inpaint-status disconnected';
        }
    } catch (e) {
        sdConnected = false;
        const indicator = statusEl.querySelector('.status-indicator');
        const text = statusEl.querySelector('.status-text');
        indicator.className = 'status-indicator disconnected';
        text.textContent = '无法检查 SD WebUI 状态';
        statusEl.className = 'inpaint-status disconnected';
    }
}

// ==================== 图片上传 ====================

function handleImageUpload(e) {
    const file = e.target.files[0];
    if (file) {
        loadImageFile(file);
    }
}

function handlePaste(e) {
    // 只在模态框打开时处理粘贴
    const modal = document.getElementById('inpaintModal');
    if (!modal || !modal.classList.contains('show')) return;

    const items = e.clipboardData.items;
    for (const item of items) {
        if (item.type.startsWith('image/')) {
            const file = item.getAsFile();
            loadImageFile(file);
            break;
        }
    }
}

function loadImageFile(file) {
    const reader = new FileReader();
    reader.onload = (e) => {
        const base64 = e.target.result;
        originalImageBase64 = base64.split(',')[1]; // 移除前缀

        const img = new Image();
        img.onload = () => {
            originalImage = img;
            setupCanvas(img);
            showWorkspace();
        };
        img.src = base64;
    };
    reader.readAsDataURL(file);
}

function setupCanvas(img) {
    // 计算适合的显示尺寸
    const maxWidth = 600;
    const maxHeight = 500;
    let width = img.width;
    let height = img.height;

    if (width > maxWidth) {
        height = (maxWidth / width) * height;
        width = maxWidth;
    }
    if (height > maxHeight) {
        width = (maxHeight / height) * width;
        height = maxHeight;
    }

    // 设置 Canvas 尺寸
    inpaintCanvas.width = width;
    inpaintCanvas.height = height;
    inpaintMaskCanvas.width = width;
    inpaintMaskCanvas.height = height;

    // 绘制原图
    inpaintCtx.drawImage(img, 0, 0, width, height);

    // 初始化遮罩（透明）
    inpaintMaskCtx.clearRect(0, 0, width, height);

    // 绑定绘图事件
    inpaintCanvas.onmousedown = startDrawing;
    inpaintCanvas.onmousemove = draw;
    inpaintCanvas.onmouseup = stopDrawing;
    inpaintCanvas.onmouseleave = stopDrawing;

    // 触摸支持
    inpaintCanvas.ontouchstart = (e) => { e.preventDefault(); startDrawing(e.touches[0]); };
    inpaintCanvas.ontouchmove = (e) => { e.preventDefault(); draw(e.touches[0]); };
    inpaintCanvas.ontouchend = stopDrawing;
}

function showWorkspace() {
    document.getElementById('inpaintUpload').style.display = 'none';
    document.getElementById('inpaintWorkspace').style.display = 'block';
    document.getElementById('inpaintOptions').style.display = 'block';
    document.getElementById('startInpaint').disabled = false;
}

// ==================== 绘图标注 ====================

function getCanvasCoords(e) {
    const rect = inpaintCanvas.getBoundingClientRect();
    return {
        x: e.clientX - rect.left,
        y: e.clientY - rect.top
    };
}

function startDrawing(e) {
    isDrawing = true;
    const coords = getCanvasCoords(e);
    drawMask(coords.x, coords.y);
}

function draw(e) {
    if (!isDrawing) return;
    const coords = getCanvasCoords(e);
    drawMask(coords.x, coords.y);
}

function stopDrawing() {
    isDrawing = false;
}

function drawMask(x, y) {
    // 在主 Canvas 上绘制半透明红色标记（视觉反馈）
    inpaintCtx.fillStyle = 'rgba(255, 0, 0, 0.3)';
    inpaintCtx.beginPath();
    inpaintCtx.arc(x, y, brushSize, 0, Math.PI * 2);
    inpaintCtx.fill();

    // 在遮罩 Canvas 上绘制白色（实际遮罩）
    inpaintMaskCtx.fillStyle = 'white';
    inpaintMaskCtx.beginPath();
    inpaintMaskCtx.arc(x, y, brushSize, 0, Math.PI * 2);
    inpaintMaskCtx.fill();
}

function clearInpaintMask() {
    if (!inpaintCtx || !inpaintMaskCtx || !originalImage) return;

    // 重绘原图
    const maxWidth = 600;
    const maxHeight = 500;
    let width = originalImage.width;
    let height = originalImage.height;

    if (width > maxWidth) {
        height = (maxWidth / width) * height;
        width = maxWidth;
    }
    if (height > maxHeight) {
        width = (maxHeight / height) * width;
        height = maxHeight;
    }

    inpaintCtx.drawImage(originalImage, 0, 0, width, height);
    inpaintMaskCtx.clearRect(0, 0, inpaintMaskCanvas.width, inpaintMaskCanvas.height);
}

function resetInpaintImage() {
    originalImage = null;
    originalImageBase64 = null;

    document.getElementById('inpaintUpload').style.display = 'block';
    document.getElementById('inpaintWorkspace').style.display = 'none';
    document.getElementById('inpaintOptions').style.display = 'none';
    document.getElementById('inpaintResult').style.display = 'none';
    document.getElementById('startInpaint').disabled = true;
    document.getElementById('inpaintFile').value = '';
}

// ==================== 问题类型选择 ====================

function onProblemTypeChange() {
    const typeSelect = document.getElementById('problemType');
    const subtypeSelect = document.getElementById('problemSubtype');

    if (!typeSelect || !subtypeSelect) return;

    const type = typeSelect.value;
    const subtypes = PROBLEM_SUBTYPES[type] || [];

    subtypeSelect.innerHTML = '';
    subtypes.forEach(sub => {
        const option = document.createElement('option');
        option.value = sub.value;
        option.textContent = sub.label;
        subtypeSelect.appendChild(option);
    });
}

// ==================== 提交修复 ====================

async function submitInpaint() {
    if (!originalImageBase64 || !sdConnected) {
        Utils.showStatus('请先上传图片并确保 SD WebUI 已连接', 'error');
        return;
    }

    const startBtn = document.getElementById('startInpaint');
    startBtn.disabled = true;
    startBtn.textContent = '修复中...';

    // 获取遮罩
    const maskBase64 = inpaintMaskCanvas.toDataURL('image/png').split(',')[1];

    // 获取选项
    const problemType = document.getElementById('problemType').value;
    const subtype = document.getElementById('problemSubtype').value;
    const description = document.getElementById('problemDescription').value;

    try {
        const response = await fetch('/api/inpaint', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                image: originalImageBase64,
                mask: maskBase64,
                problem_type: problemType,
                subtype: subtype,
                description: description
            })
        });

        const data = await response.json();

        if (data.success) {
            showResult(data);
            Utils.showStatus('修复完成！', 'success');
        } else {
            Utils.showStatus('修复失败：' + data.error, 'error');
        }
    } catch (e) {
        Utils.showStatus('请求失败：' + e.message, 'error');
    } finally {
        startBtn.disabled = false;
        startBtn.textContent = '✨ 开始修复';
    }
}

// ==================== 结果展示 ====================

function showResult(data) {
    const resultSection = document.getElementById('inpaintResult');

    // 显示原图
    document.getElementById('originalImage').src = 'data:image/png;base64,' + originalImageBase64;

    // 显示结果图
    document.getElementById('resultImage').src = 'data:image/png;base64,' + data.image;

    // 显示使用的 prompt
    document.getElementById('resultPrompt').value = data.prompt;

    // 隐藏工作区，显示结果
    document.getElementById('inpaintWorkspace').style.display = 'none';
    document.getElementById('inpaintOptions').style.display = 'none';
    resultSection.style.display = 'block';

    // 保存结果 base64 用于下载
    resultSection.dataset.resultBase64 = data.image;
}

function downloadInpaintResult() {
    const resultSection = document.getElementById('inpaintResult');
    const base64 = resultSection.dataset.resultBase64;

    if (!base64) {
        Utils.showStatus('没有可下载的结果', 'error');
        return;
    }

    const link = document.createElement('a');
    link.href = 'data:image/png;base64,' + base64;
    link.download = 'inpaint_result_' + Date.now() + '.png';
    link.click();
}

function retryInpaint() {
    // 重新显示工作区
    document.getElementById('inpaintWorkspace').style.display = 'block';
    document.getElementById('inpaintOptions').style.display = 'block';
    document.getElementById('inpaintResult').style.display = 'none';

    // 清除遮罩
    clearInpaintMask();
}

// ==================== 模态框打开/关闭 ====================

function openInpaintModal() {
    Utils.openModal('inpaintModal');
    checkSDStatus();
}

// 页面加载时初始化
document.addEventListener('DOMContentLoaded', initInpaint);