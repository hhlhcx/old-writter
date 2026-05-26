#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use std::process::{Child, Command, Stdio};
use std::sync::Mutex;
use std::env;
#[cfg(target_os = "windows")]
use std::os::windows::process::CommandExt;

fn find_project_root() -> std::path::PathBuf {
    let exe_dir = env::current_exe()
        .ok()
        .and_then(|p| p.parent().map(|d| d.to_path_buf()))
        .unwrap_or_default();

    let mut root = exe_dir.clone();
    loop {
        if root.join("backend").join("server.py").exists() {
            return root;
        }
        if !root.pop() {
            return exe_dir;
        }
    }
}

fn find_python() -> std::path::PathBuf {
    let anaconda = env::var("USERPROFILE")
        .map(|p| std::path::PathBuf::from(p).join("Desktop").join("resource").join("anaconda").join("python.exe"))
        .unwrap_or_default();

    if anaconda.exists() {
        anaconda
    } else {
        std::path::PathBuf::from("python")
    }
}

fn spawn_backend() -> Option<Child> {
    let root = find_project_root();
    let python = find_python();

    let mut cmd = Command::new(&python);
    cmd.args(["-m", "backend.server"])
       .current_dir(&root)
       .stdout(Stdio::null())
       .stderr(Stdio::null());

    #[cfg(target_os = "windows")]
    {
        cmd.creation_flags(0x08000000); // CREATE_NO_WINDOW
    }

    cmd.spawn().ok()
}

fn main() {
    let backend: Mutex<Option<Child>> = Mutex::new(spawn_backend());

    tauri::Builder::default()
        .on_window_event(move |_window, event| {
            if let tauri::WindowEvent::Destroyed = event {
                if let Ok(mut guard) = backend.lock() {
                    if let Some(ref mut child) = *guard {
                        let _ = child.kill();
                    }
                }
            }
        })
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}
