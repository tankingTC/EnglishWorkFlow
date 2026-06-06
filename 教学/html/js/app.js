/* PEMA工作流教学 - 轮播逻辑 + 动画控制 */

class Carousel {
    constructor() {
        this.currentSlide = 0;
        this.totalSlides = 7;
        this.autoPlayInterval = null;
        this.isAutoPlaying = false;
        this.slidesContainer = document.querySelector('.slides-container');
        this.navDots = document.querySelectorAll('.nav-dot');
        this.progressFill = document.querySelector('.progress-fill');
        this.btnPrev = document.querySelector('.btn-prev');
        this.btnNext = document.querySelector('.btn-next');
        this.btnAutoPlay = document.querySelector('.btn-auto-play');
        
        this.init();
    }
    
    init() {
        // 绑定导航点点击事件
        this.navDots.forEach((dot, index) => {
            dot.addEventListener('click', () => this.goTo(index));
        });
        
        // 绑定上下页按钮
        this.btnPrev.addEventListener('click', () => this.prev());
        this.btnNext.addEventListener('click', () => this.next());
        
        // 绑定自动播放按钮
        this.btnAutoPlay.addEventListener('click', () => this.toggleAutoPlay());
        
        // 绑定键盘事件
        document.addEventListener('keydown', (e) => {
            if (e.key === 'ArrowLeft') this.prev();
            if (e.key === 'ArrowRight') this.next();
            if (e.key === ' ') {
                e.preventDefault();
                this.toggleAutoPlay();
            }
        });
        
        // 初始化显示
        this.updateUI();
        
        // 触发第一页动画
        setTimeout(() => {
            this.triggerAnimations(0);
        }, 100);
    }
    
    // 切换到指定页
    goTo(index) {
        if (index < 0 || index >= this.totalSlides) return;
        this.currentSlide = index;
        this.updateUI();
        this.triggerAnimations(index);
    }
    
    // 下一页
    next() {
        if (this.currentSlide < this.totalSlides - 1) {
            this.currentSlide++;
            this.updateUI();
            this.triggerAnimations(this.currentSlide);
        } else if (this.isAutoPlaying) {
            // 自动播放到最后一页停止
            this.stopAutoPlay();
        }
    }
    
    // 上一页
    prev() {
        if (this.currentSlide > 0) {
            this.currentSlide--;
            this.updateUI();
            this.triggerAnimations(this.currentSlide);
        }
    }
    
    // 切换自动播放
    toggleAutoPlay() {
        if (this.isAutoPlaying) {
            this.stopAutoPlay();
        } else {
            this.startAutoPlay();
        }
    }
    
    // 开始自动播放
    startAutoPlay() {
        this.isAutoPlaying = true;
        this.btnAutoPlay.textContent = '暂停播放';
        this.btnAutoPlay.classList.add('active');
        this.autoPlayInterval = setInterval(() => this.next(), 5000);
    }
    
    // 停止自动播放
    stopAutoPlay() {
        this.isAutoPlaying = false;
        this.btnAutoPlay.textContent = '自动播放';
        this.btnAutoPlay.classList.remove('active');
        if (this.autoPlayInterval) {
            clearInterval(this.autoPlayInterval);
            this.autoPlayInterval = null;
        }
    }
    
    // 更新UI
    updateUI() {
        // 更新轮播位置
        this.slidesContainer.style.transform = `translateX(-${this.currentSlide * 100}%)`;
        
        // 更新导航点
        this.navDots.forEach((dot, index) => {
            dot.classList.toggle('active', index === this.currentSlide);
        });
        
        // 更新进度条
        const progress = ((this.currentSlide + 1) / this.totalSlides) * 100;
        this.progressFill.style.width = `${progress}%`;
        
        // 更新按钮状态
        this.btnPrev.disabled = this.currentSlide === 0;
        this.btnNext.disabled = this.currentSlide === this.totalSlides - 1;
    }
    
    // 触发当前页的动画
    triggerAnimations(slideIndex) {
        const slide = document.querySelectorAll('.slide')[slideIndex];
        if (!slide) return;
        
        // 重置动画
        const animatedElements = slide.querySelectorAll('.fade-in, .fade-in-left, .fade-in-right, .scale-in');
        animatedElements.forEach(el => {
            el.style.animation = 'none';
            el.offsetHeight; // 触发重排
            el.style.animation = '';
        });
    }
}

// 页面加载完成后初始化
document.addEventListener('DOMContentLoaded', () => {
    window.carousel = new Carousel();
    
    // 初始化交互功能
    initInteractions();
});

// 初始化交互功能
function initInteractions() {
    // 卡片点击展开
    document.querySelectorAll('.card-header').forEach(header => {
        header.addEventListener('click', () => {
            const card = header.closest('.card');
            const body = card.querySelector('.card-body');
            if (body) {
                body.style.display = body.style.display === 'none' ? 'block' : 'none';
                card.classList.toggle('expanded');
            }
        });
    });
    
    // 工作流节点点击
    document.querySelectorAll('.workflow-node').forEach(node => {
        node.addEventListener('click', () => {
            showNodeDetail(node.dataset.node);
        });
    });
    
    // 折叠面板点击
    document.querySelectorAll('.collapse-header').forEach(header => {
        header.addEventListener('click', () => {
            const collapse = header.closest('.collapse');
            collapse.classList.toggle('open');
        });
    });
}

// 显示节点详情
function showNodeDetail(nodeId) {
    const details = {
        'docx': {
            title: 'DOCX文件',
            content: '输入的教材文本文件，包含21天的教学内容。'
        },
        'parse': {
            title: '内容解析',
            content: '使用AI模型识别文档结构，提取教学目标、时间轴、词汇等10个模块。'
        },
        'images': {
            title: '单词配图',
            content: '使用AI生成单词对应的图片，帮助学生理解词汇含义。'
        },
        'audio': {
            title: '音频生成',
            content: '使用TTS技术将英文文本转换为语音，支持女声和男声。'
        },
        'layout': {
            title: '自动排版',
            content: '使用HTML模板将数据渲染成美观的页面布局。'
        },
        'pdf': {
            title: 'PDF渲染',
            content: '使用浏览器引擎将HTML页面渲染成PDF文件。'
        },
        'merge': {
            title: '合并输出',
            content: '将多个PDF文件合并成一个完整的教材。'
        }
    };
    
    const detail = details[nodeId];
    if (!detail) return;
    
    // 创建或更新对话框
    let dialog = document.getElementById('node-dialog');
    if (!dialog) {
        dialog = document.createElement('div');
        dialog.id = 'node-dialog';
        dialog.className = 'dialog';
        dialog.innerHTML = `
            <div class="dialog-content">
                <div class="dialog-header">
                    <div class="dialog-title"></div>
                    <button class="dialog-close">×</button>
                </div>
                <div class="dialog-body"></div>
            </div>
        `;
        document.body.appendChild(dialog);
        
        // 绑定关闭事件
        dialog.querySelector('.dialog-close').addEventListener('click', () => {
            dialog.classList.remove('show');
        });
        dialog.addEventListener('click', (e) => {
            if (e.target === dialog) {
                dialog.classList.remove('show');
            }
        });
    }
    
    dialog.querySelector('.dialog-title').textContent = detail.title;
    dialog.querySelector('.dialog-body').textContent = detail.content;
    dialog.classList.add('show');
}
