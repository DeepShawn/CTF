import SwiftUI
import UIKit

enum WorkspacePage: String, CaseIterable, Identifiable {
    case tools = ""
    case learn, scripts, kali, resources, profile

    var id: String { rawValue }

    var title: String {
        switch self {
        case .tools: "工具"
        case .learn: "学习"
        case .scripts: "代码库"
        case .kali: "指南"
        case .resources: "资源"
        case .profile: "我的"
        }
    }

    var symbol: String {
        switch self {
        case .tools: "wrench.and.screwdriver"
        case .learn: "book.closed"
        case .scripts: "curlybraces"
        case .kali: "terminal"
        case .resources: "link"
        case .profile: "person.crop.circle"
        }
    }
}

@main
struct CTFKitApp: App {
    var body: some Scene {
        WindowGroup {
            WorkspaceView()
        }
    }
}

struct WorkspaceView: View {
    @StateObject private var browser = WorkspaceBrowser()

    var body: some View {
        Group {
            if let message = browser.errorMessage {
                ContentUnavailableView("无法打开工具包", systemImage: "exclamationmark.triangle", description: Text(message))
            } else {
                WorkspaceSurface(browser: browser)
            }
        }
            .ignoresSafeArea(edges: .top)
            .safeAreaInset(edge: .bottom, spacing: 0) {
                navigationDock
                    .padding(.horizontal, 10)
                    .padding(.vertical, 6)
            }
            .sheet(item: $browser.export) { file in
                FileShareView(url: file.url)
            }
    }

    @ViewBuilder private var navigationDock: some View {
        if #available(iOS 26.0, *) {
            GlassEffectContainer(spacing: 10) {
                dock
                    .padding(5)
                    .glassEffect(.regular, in: .capsule)
            }
        } else {
            dock
                .padding(5)
                .background(.regularMaterial, in: Capsule())
        }
    }

    private var dock: some View {
        HStack(spacing: 2) {
            ForEach(WorkspacePage.allCases) { page in
                Button {
                    browser.open(page)
                } label: {
                    VStack(spacing: 4) {
                        Image(systemName: page.symbol)
                            .font(.system(size: 16, weight: .semibold))
                        Text(page.title)
                            .font(.caption2.weight(.medium))
                    }
                    .frame(minWidth: 0, maxWidth: .infinity, minHeight: 44)
                    .foregroundStyle(browser.page == page ? Color.accentColor : Color.primary)
                    .background(browser.page == page ? Color.accentColor.opacity(0.14) : Color.clear, in: Capsule())
                    .contentShape(Capsule())
                }
                .buttonStyle(.plain)
                .accessibilityAddTraits(browser.page == page ? .isSelected : [])
            }
        }
        .frame(maxWidth: 560)
    }
}

struct FileShareView: UIViewControllerRepresentable {
    let url: URL

    func makeUIViewController(context: Context) -> UIActivityViewController {
        UIActivityViewController(activityItems: [url], applicationActivities: nil)
    }

    func updateUIViewController(_ controller: UIActivityViewController, context: Context) {}
}
