use serde::Serialize;
use std::process::{Command, Child};
use std::sync::Mutex;
use tauri::Manager;

#[derive(Serialize)]
struct SystemInfo {
    platform: String,
    arch: String,
    hostname: String,
    os_version: String,
    memory_total: String,
}

struct BackendProcess(Mutex<Option<Child>>);

#[tauri::command]
fn get_system_info() -> SystemInfo {
    SystemInfo {
        platform: std::env::consts::OS.to_string(),
        arch: std::env::consts::ARCH.to_string(),
        hostname: hostname::get()
            .map(|h| h.to_string_lossy().to_string())
            .unwrap_or_else(|_| "未知".to_string()),
        os_version: get_os_version(),
        memory_total: get_memory_info(),
    }
}

fn get_os_version() -> String {
    #[cfg(target_os = "windows")]
    {
        "Windows".to_string()
    }
    #[cfg(target_os = "macos")]
    {
        "macOS".to_string()
    }
    #[cfg(target_os = "linux")]
    {
        "Linux".to_string()
    }
    #[cfg(not(any(target_os = "windows", target_os = "macos", target_os = "linux")))]
    {
        "未知".to_string()
    }
}

fn get_memory_info() -> String {
    "可用".to_string()
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_shell::init())
        .plugin(tauri_plugin_log::Builder::default().level(log::LevelFilter::Info).build())
        .invoke_handler(tauri::generate_handler![get_system_info])
        .setup(|app| {
            // 获取资源目录
            let resource_dir = app.path().resource_dir().expect("无法获取资源目录");
            let server_path = resource_dir.join("bin").join("agent-memory-bank-server-x86_64-pc-windows-msvc.exe");
            
            log::info!("后端服务路径: {:?}", server_path);
            
            // 启动后端服务
            let child = Command::new(&server_path)
                .spawn()
                .expect("启动后端服务失败");
            
            // 保存子进程引用
            app.manage(BackendProcess(Mutex::new(Some(child))));
            
            log::info!("后端服务已启动");
            Ok(())
        })
        .run(tauri::generate_context!())
        .expect("启动 Tauri 应用时出错");
}
