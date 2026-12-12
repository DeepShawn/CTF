import Foundation
import Network

/// Serve one bundled document on the device's loopback interface.
final class LocalAssetServer {
    private let queue = DispatchQueue(label: "ctfkit.bundle-server")
    private let listener: NWListener
    private let data: Data
    private let terminator = Data([13, 10, 13, 10])

    init(document: Data) throws {
        data = document
        let parameters = NWParameters.tcp
        let port = NWEndpoint.Port(rawValue: 47831)!
        // Bind to loopback and supply the port only to NWListener. A second
        // nonzero port in requiredLocalEndpoint is rejected with EINVAL.
        parameters.requiredInterfaceType = .loopback
        parameters.allowLocalEndpointReuse = true
        listener = try NWListener(using: parameters, on: port)
    }

    func start(_ callback: @escaping (Result<URL, Error>) -> Void) {
        listener.stateUpdateHandler = { [weak self] state in
            switch state {
            case .ready:
                guard let port = self?.listener.port?.rawValue,
                      let url = URL(string: "http://127.0.0.1:\(port)/CTFKit.html") else {
                    callback(.failure(URLError(.cannotConnectToHost)))
                    return
                }
                callback(.success(url))
            case .failed(let error): callback(.failure(error))
            default: break
            }
        }
        listener.newConnectionHandler = { [weak self] connection in
            guard let self else { connection.cancel(); return }
            connection.start(queue: self.queue)
            self.read(connection, received: Data())
            self.queue.asyncAfter(deadline: .now() + .seconds(45)) { connection.cancel() }
        }
        listener.start(queue: queue)
    }

    private func read(_ connection: NWConnection, received: Data) {
        connection.receive(minimumIncompleteLength: 1, maximumLength: 8192) { [weak self] segment, _, complete, error in
            guard let self, let segment, error == nil else { connection.cancel(); return }
            let request = received + segment
            guard request.count <= 8192 else { connection.cancel(); return }
            if request.range(of: self.terminator) != nil {
                self.respond(connection, request: request)
            } else if complete {
                connection.cancel()
            } else {
                self.read(connection, received: request)
            }
        }
    }

    private func respond(_ connection: NWConnection, request: Data) {
        let lines = String(decoding: request, as: UTF8.self).components(separatedBy: "\r\n")
        let host = "host: 127.0.0.1:\(listener.port?.rawValue ?? 0)"
        let valid = lines.first == "GET /CTFKit.html HTTP/1.1" && lines.contains { $0.lowercased() == host }
        let body = valid ? data : Data()
        let status = valid ? "200 OK" : "404 Not Found"
        let headers = Data("HTTP/1.1 \(status)\r\nContent-Type: text/html; charset=utf-8\r\nContent-Length: \(body.count)\r\nCache-Control: no-store\r\nConnection: close\r\n\r\n".utf8)
        connection.send(content: headers, completion: .contentProcessed { error in
            guard error == nil else { connection.cancel(); return }
            connection.send(content: body, completion: .contentProcessed { _ in connection.cancel() })
        })
    }

    deinit { listener.cancel() }
}
