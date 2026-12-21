#define UNICODE
#define _UNICODE
#include <windows.h>
#include <wchar.h>
int WINAPI wWinMain(HINSTANCE h, HINSTANCE prev, PWSTR args, int show) {
    WCHAR base[32768], exe[32768], cmd[] = L"python.exe -B human_app.py";
    DWORD n = GetModuleFileNameW(NULL, base, 32768);
    if (!n || n >= 32730 || !wcsrchr(base, L'\\')) return 1;
    wcscpy(wcsrchr(base, L'\\'), L"\\runtime");
    wcscpy(exe, base);
    wcscat(exe, L"\\python.exe");
    STARTUPINFOW si = {0};
    PROCESS_INFORMATION pi = {0};
    si.cb = sizeof(si);
    if (!CreateProcessW(exe, cmd, NULL, NULL, FALSE, CREATE_NO_WINDOW, NULL, base, &si, &pi)) {
        MessageBoxW(NULL,L"압축 파일을 모두 풀고 실행하세요. 실행 파일과 runtime 폴더가 같은 위치에 있어야 합니다.",L"녹화 준비 오류",MB_ICONERROR);
        return 1;
    }
    WaitForSingleObject(pi.hProcess, INFINITE);
    DWORD code;
    GetExitCodeProcess(pi.hProcess,&code);
    CloseHandle(pi.hThread);
    CloseHandle(pi.hProcess);
    if (code) MessageBoxW(NULL,L"녹화 프로그램이 중단되었습니다. runtime 폴더와 설치 상태를 확인하세요.",L"실행 오류",MB_ICONERROR);
    return code;
}
