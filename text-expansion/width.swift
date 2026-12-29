// Width of a single unwrapped line, in points. Leave font fallback to Core Text.
import AppKit
import CoreText

func width(_ text: String, _ font: NSFont, language: String? = nil) -> Double {
    var attributes: [NSAttributedString.Key: Any] = [.font: font]
    if let language {
        attributes[NSAttributedString.Key(kCTLanguageAttributeName as String)] = language
    }
    let line = CTLineCreateWithAttributedString(NSAttributedString(string: text, attributes: attributes))
    return CTLineGetTypographicBounds(line, nil, nil, nil)
}

guard let arial = NSFont(name: "ArialUnicodeMS", size: 14) else {
    fatalError("Install Arial Unicode MS to run the comparison.")
}
let system = NSFont.systemFont(ofSize: 14)
let input = try JSONDecoder().decode([[String]].self, from: FileHandle.standardInput.readDataToEndOfFile())
for font in [arial, system] {
    precondition(width("WW", font) > width("ii", font))
    precondition(width("日本語", font) > 0)
}
let advances = input.map { pair -> [Double] in
    precondition(pair.count == 2 && ["en", "ja"].contains(pair[0]))
    let text = pair[1]
    return [width(text, arial), width(text, system), width(text, system, language: pair[0])]
}
FileHandle.standardOutput.write(try JSONEncoder().encode(advances))
