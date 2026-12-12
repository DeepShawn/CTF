import SwiftUI
import UIKit

enum WorkspacePage: String, CaseIterable, Identifiable {
    case tools = ""
    case python, book, scripts, learn, courses, kali, resources, profile

    static let primary: [Self] = [.tools, .python, .book, .scripts]
    static let secondary: [Self] = [.courses, .learn, .kali, .resources, .profile]

    var id: String { rawValue }

    var title: String {
        switch self {
        case .tools: "工具"
        case .python: "Python"
        case .book: "教材目录"
        case .courses: "CryptoHack 课程"
        case .learn: "赛前学习"
        case .scripts: "代码库"
        case .kali: "Kali 指南"
        case .resources: "资源"
        case .profile: "我的"
        }
    }

    var symbol: String {
        switch self {
        case .tools: "wrench.and.screwdriver"
        case .python: "terminal"
        case .book: "book.closed"
        case .courses: "books.vertical"
        case .learn: "graduationcap"
        case .scripts: "curlybraces"
        case .kali: "doc.text"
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

    private func dockItem(_ title: String, _ symbol: String, selected: Bool) -> some View {
        VStack(spacing: 4) {
            Image(systemName: symbol)
                .font(.system(size: 17, weight: .semibold))
            Text(title).font(.caption2.weight(.medium)).lineLimit(1).minimumScaleFactor(0.8)
        }
        .frame(minWidth: 0, maxWidth: .infinity, minHeight: 48)
        .foregroundStyle(selected ? Color.accentColor : Color.primary)
        .background(selected ? Color.accentColor.opacity(0.14) : Color.clear, in: Capsule())
        .contentShape(Capsule())
        .accessibilityAddTraits(selected ? .isSelected : [])
    }

    private var dock: some View {
        HStack(spacing: 2) {
            ForEach(WorkspacePage.primary) { page in
                Button { browser.open(page) } label: {
                    dockItem(page.title, page.symbol, selected: browser.page == page)
                }
                .buttonStyle(.plain)
            }
            Menu {
                ForEach(WorkspacePage.secondary) { page in
                    Button { browser.open(page) } label: {
                        Label(page.title, systemImage: page.symbol)
                    }
                }
            } label: {
                dockItem("更多", "ellipsis", selected: WorkspacePage.secondary.contains(browser.page))
            }
            .buttonStyle(.plain)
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
