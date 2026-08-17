import webview

if __name__ == '__main__':
    webview.create_window(
        'ShuttleFlow',
        'https://shuttleflow1.onrender.com/',
        width=1400,
        height=900
    )
    webview.start()