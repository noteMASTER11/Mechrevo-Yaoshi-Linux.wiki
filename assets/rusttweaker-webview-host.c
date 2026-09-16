#include <windows.h>

static HWND tweaker;
static HWND webview;
static LONG_PTR original_style;
static int detached;

static int starts_with(const char *value, const char *prefix)
{
    while (*prefix) {
        if (*value++ != *prefix++) return 0;
    }
    return 1;
}

static BOOL CALLBACK find_tweaker(HWND hwnd, LPARAM unused)
{
    char class_name[256] = {0};
    char title[256] = {0};
    RECT rect;
    (void)unused;

    GetClassNameA(hwnd, class_name, sizeof(class_name));
    GetWindowTextA(hwnd, title, sizeof(title));
    GetWindowRect(hwnd, &rect);
    if (starts_with(class_name, "HwndWrapper[RustTweaker") &&
        IsWindowVisible(hwnd) && rect.left > -10000 && rect.right > rect.left) {
        tweaker = hwnd;
        return FALSE;
    }
    return TRUE;
}

static BOOL CALLBACK find_webview(HWND hwnd, LPARAM unused)
{
    char class_name[256] = {0};
    char title[256] = {0};
    (void)unused;

    GetClassNameA(hwnd, class_name, sizeof(class_name));
    GetWindowTextA(hwnd, title, sizeof(title));
    if (!lstrcmpA(class_name, "Chrome_WidgetWin_1") &&
        (!lstrcmpA(title, "Vite App") || !webview)) {
        webview = hwnd;
        if (!lstrcmpA(title, "Vite App")) return FALSE;
    }
    return TRUE;
}

static void sync_webview(void)
{
    RECT main_rect;
    int width;
    int height;

    if (!IsWindow(tweaker) || !IsWindow(webview)) return;
    GetWindowRect(tweaker, &main_rect);

    /* RustTweaker 2.2.2 XAML: WebView2 Margin="16,64,16,16". */
    width = (main_rect.right - main_rect.left) - 32;
    height = (main_rect.bottom - main_rect.top) - 80;
    if (width < 1 || height < 1) return;

    SetWindowPos(webview, HWND_TOP,
        main_rect.left + 16, main_rect.top + 64, width, height,
        SWP_NOACTIVATE | SWP_SHOWWINDOW);
}

void WINAPI mainCRTStartup(void)
{
    int missing_ticks = 0;

    for (;;) {
        if (!IsWindow(tweaker)) {
            tweaker = 0;
            webview = 0;
            detached = 0;
            EnumWindows(find_tweaker, 0);
            if (!tweaker) {
                if (++missing_ticks > 600) ExitProcess(2);
                Sleep(100);
                continue;
            }
            missing_ticks = 0;
        }

        if (!IsWindow(webview)) {
            webview = 0;
            EnumChildWindows(tweaker, find_webview, 0);
            if (!webview) {
                Sleep(50);
                continue;
            }
        }

        if (!detached) {
            original_style = GetWindowLongPtrA(webview, GWL_STYLE);
            SetParent(webview, 0);
            SetWindowLongPtrA(webview, GWL_STYLE,
                (original_style & ~WS_CHILD) | WS_POPUP | WS_VISIBLE);
            SetWindowLongPtrA(webview, GWLP_HWNDPARENT, (LONG_PTR)tweaker);
            SetWindowPos(webview, HWND_TOP, 0, 0, 0, 0,
                SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE |
                SWP_SHOWWINDOW | SWP_FRAMECHANGED);
            detached = 1;
        }

        if (!IsWindowVisible(tweaker)) {
            ShowWindow(webview, SW_HIDE);
        } else {
            sync_webview();
        }
        Sleep(33);
    }
}
