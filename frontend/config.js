// 前端 API 配置文件
// 生产环境请修改此文件中的 API_BASE 为实际的后端地址

(function() {
    // 生产环境配置
    window.API_BASE = 'http://localhost:8000';  // 修改为实际后端地址
    
    // 或者从当前页面 URL 自动推断（如果前后端部署在同一域名）
    // window.API_BASE = '';
})();
