import Foundation
import Vision
import ImageIO
for path in CommandLine.arguments.dropFirst() {
 do {
 let url=URL(fileURLWithPath:path)
 let request=VNDetectFaceRectanglesRequest()
 try VNImageRequestHandler(url:url).perform([request])
 let faces=(request.results ?? []).map { obs -> [String:Double] in
 let b=obs.boundingBox
 return ["x":b.origin.x,"y":1-b.origin.y-b.height,"w":b.width,"h":b.height]
 }
 let obj:[String:Any]=["path":path,"faces":faces]
 let data=try JSONSerialization.data(withJSONObject:obj,options:[.sortedKeys])
 print(String(data:data,encoding:.utf8)!)
 }catch{print(error.localizedDescription)}
}
