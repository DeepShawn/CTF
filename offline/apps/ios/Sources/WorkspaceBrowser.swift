import SwiftUI
import UIKit
import WebKit

struct WorkspaceExport: Identifiable {
    let url: URL
    var id: URL { url }
}

struct WorkspaceSurface: UIViewRepresentable {
    @ObservedObject var browser: WorkspaceBrowser

    func makeUIView(context: Context) -> WKWebView { browser.webView }

    func updateUIView(_ uiView: WKWebView, context: Context) {}
}

@MainActor
final class WorkspaceBrowser: NSObject, ObservableObject, WKNavigationDelegate, WKUIDelegate, WKDownloadDelegate {
    @Published private(set) var page: WorkspacePage = .tools
    @Published var export: WorkspaceExport?
    @Published private(set) var errorMessage: String?

    private var localAddress: URL?
    private var server: LocalAssetServer?
    private var destinations: [ObjectIdentifier: URL] = [:]
    private var loaded = false
    private var pendingPage = false

    lazy var webView: WKWebView = {
        let config = WKWebViewConfiguration()
        config.allowsInlineMediaPlayback = true
        let content = config.userContentController
        content.add(RouteReceiver(browser: self), name: "ctfkitRoute")
        content.addUserScript(WKUserScript(source: """
            (() => {
              const notify = () => window.webkit.messageHandlers.ctfkitRoute.postMessage(location.hash);
              const setup = () => { document.documentElement.dataset.native = 'ios'; notify(); };
              if (document.documentElement) setup();
              else document.addEventListener('DOMContentLoaded', setup, {once: true});
              window.addEventListener('hashchange', notify);
            })();
            """, injectionTime: .atDocumentStart, forMainFrameOnly: true))
        let view = WKWebView(frame: .zero, configuration: config)
        view.navigationDelegate = self
        view.uiDelegate = self
        view.allowsBackForwardNavigationGestures = true
        view.scrollView.contentInsetAdjustmentBehavior = .never
        startWorkspace(in: view)
        return view
    }()

    private func startWorkspace(in view: WKWebView) {
        do {
            guard let source = Bundle.main.url(forResource: "CTFKit", withExtension: "html") else {
                throw CocoaError(.fileNoSuchFile)
            }
            let server = try LocalAssetServer(document: Data(contentsOf: source, options: .mappedIfSafe))
            self.server = server
            server.start { [weak self, weak view] result in
                DispatchQueue.main.async {
                    switch result {
                    case .success(let url):
                        self?.localAddress = url
                        view?.load(URLRequest(url: url))
                    case .failure(let error): self?.errorMessage = error.localizedDescription
                    }
                }
            }
        } catch {
            DispatchQueue.main.async { self.errorMessage = error.localizedDescription }
        }
    }

    func open(_ destination: WorkspacePage) {
        page = destination
        guard loaded else { pendingPage = true; return }
        webView.evaluateJavaScript("location.hash = '#/\(destination.rawValue)'", completionHandler: nil)
    }

    fileprivate func receive(hash: String) {
        guard !pendingPage else { return }
        let segment = hash.dropFirst(2).split(separator: "/").first.map(String.init) ?? ""
        page = WorkspacePage(rawValue: segment) ?? .tools
    }

    func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
        loaded = true
        if pendingPage {
            pendingPage = false
            open(page)
        }
        if ProcessInfo.processInfo.arguments.contains("--ctfkit-smoke-test") {
            waitForPython(attempt: 0)
        }
    }

    private func waitForPython(attempt: Int) {
        guard attempt < 240 else { return }
        // Only used by the simulator check. Require a completed Python call.
        let probe = """
            (() => {
              if (document.querySelector('#py-status')?.dataset.state !== 'ready') return 'waiting';
              const demo = document.getElementById('home-demo');
              if (demo && !window.ctfkitTestStarted) {
                window.ctfkitTestStarted = true;
                demo.click();
              }
              if (document.getElementById('output')?.textContent.includes('Hello')) {
                location.hash = '#/courses/ch-intro-10';
                return 'waiting';
              }
              const run = document.getElementById('ch-run');
              if (run && !window.ctfkitLessonStarted) {
                window.ctfkitLessonStarted = true;
                run.click();
              }
              const result = document.getElementById('ch-output')?.textContent || '';
              return result.includes('ABC') && result.includes('HELLO!') ? 'ready' : 'waiting';
            })()
            """
        webView.evaluateJavaScript(probe) { [weak self] result, _ in
            if result as? String == "ready" {
                let library = FileManager.default.urls(for: .cachesDirectory, in: .userDomainMask)[0]
                try? FileManager.default.createDirectory(at: library, withIntermediateDirectories: true)
                try? "ready".write(to: library.appendingPathComponent("ctfkit-smoke"), atomically: true, encoding: .utf8)
            } else {
                DispatchQueue.main.asyncAfter(deadline: .now() + .milliseconds(500)) {
                    self?.waitForPython(attempt: attempt + 1)
                }
            }
        }
    }

    func webView(_ webView: WKWebView, decidePolicyFor action: WKNavigationAction,
                 decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        guard let url = action.request.url else { decisionHandler(.cancel); return }
        if action.shouldPerformDownload && ["blob", "data"].contains(url.scheme ?? "") {
            decisionHandler(.download)
        } else if url.scheme == "http", url.host == localAddress?.host,
                  url.port == localAddress?.port, url.path == localAddress?.path {
            decisionHandler(.allow)
        } else {
            if url.scheme == "https", action.navigationType == .linkActivated {
                UIApplication.shared.open(url)
            }
            decisionHandler(.cancel)
        }
    }

    func webView(_ webView: WKWebView, createWebViewWith configuration: WKWebViewConfiguration,
                 for navigationAction: WKNavigationAction, windowFeatures: WKWindowFeatures) -> WKWebView? {
        if let url = navigationAction.request.url, url.scheme == "https" {
            UIApplication.shared.open(url)
        }
        return nil
    }

    func webView(_ webView: WKWebView, runJavaScriptConfirmPanelWithMessage message: String,
                 initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping (Bool) -> Void) {
        guard let presenter = webView.window?.rootViewController else { completionHandler(false); return }
        let alert = UIAlertController(title: "CTFKit", message: message, preferredStyle: .alert)
        alert.addAction(UIAlertAction(title: "取消", style: .cancel) { _ in completionHandler(false) })
        alert.addAction(UIAlertAction(title: "确定", style: .default) { _ in completionHandler(true) })
        presenter.present(alert, animated: true)
    }

    func webView(_ webView: WKWebView, navigationAction: WKNavigationAction, didBecome download: WKDownload) {
        download.delegate = self
    }

    func download(_ download: WKDownload, decideDestinationUsing response: URLResponse,
                  suggestedFilename: String, completionHandler: @escaping (URL?) -> Void) {
        let filename = URL(fileURLWithPath: suggestedFilename).lastPathComponent
        guard !filename.isEmpty, ![".", ".."].contains(filename) else { completionHandler(nil); return }
        let folder = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString, isDirectory: true)
        do {
            try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: false)
            let target = folder.appendingPathComponent(filename)
            destinations[ObjectIdentifier(download)] = target
            completionHandler(target)
        } catch {
            completionHandler(nil)
        }
    }

    func downloadDidFinish(_ download: WKDownload) {
        if let url = destinations.removeValue(forKey: ObjectIdentifier(download)) {
            export = WorkspaceExport(url: url)
        }
    }

    func download(_ download: WKDownload, didFailWithError error: Error, resumeData: Data?) {
        destinations.removeValue(forKey: ObjectIdentifier(download))
    }
}

@MainActor
private final class RouteReceiver: NSObject, WKScriptMessageHandler {
    weak var browser: WorkspaceBrowser?

    init(browser: WorkspaceBrowser) { self.browser = browser }

    func userContentController(_ userContentController: WKUserContentController, didReceive message: WKScriptMessage) {
        if let hash = message.body as? String { browser?.receive(hash: hash) }
    }
}
