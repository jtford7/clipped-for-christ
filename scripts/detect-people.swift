// Prints one JSON line per image: the largest face and the largest standing person (normalized, top-left origin).
// Usage: swift scripts/detect-people.swift frame1.jpg frame2.jpg ...
import Foundation
import Vision

func box(_ b: CGRect) -> [String: Double] {
    return ["x": b.origin.x, "y": 1 - b.origin.y - b.height, "w": b.width, "h": b.height]
}

for path in CommandLine.arguments.dropFirst() {
    do {
        let handler = VNImageRequestHandler(url: URL(fileURLWithPath: path))
        let faces = VNDetectFaceRectanglesRequest()
        let people = VNDetectHumanRectanglesRequest()
        people.upperBodyOnly = false
        try handler.perform([faces, people])
        let f = (faces.results ?? []).map { box($0.boundingBox) }
        // Skip audience heads along the bottom edge: keep people whose box starts above 70% of the height.
        let p = (people.results ?? []).map { box($0.boundingBox) }.filter { $0["y"]! < 0.7 }
        let obj: [String: Any] = ["path": path, "faces": f, "people": p]
        let data = try JSONSerialization.data(withJSONObject: obj, options: [.sortedKeys])
        print(String(data: data, encoding: .utf8)!)
    } catch {
        print("{\"path\":\"\(path)\",\"faces\":[],\"people\":[]}")
    }
}
