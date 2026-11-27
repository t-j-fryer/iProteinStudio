import CoreFoundation
import Foundation

/// Shares design settings across Macs. The policy is shared with the CLI/MCP
/// inspector and allows only known values. New request fields are private by default.
enum PortableDesignRecipe {
    static let format = "iproteinstudio.design-recipe"
    static let maximumBytes = 128 * 1024

    struct Policy: Decodable {
        struct Fields: Decodable {
            let required: Set<String>
            let numeric: Set<String>
            let switches: Set<String>
            let numeric_arrays: Set<String>
            let options: [String: Set<String>]
            let option_arrays: [String: Set<String>]
            let objects: [String: Set<String>]
            let indexed_numeric_maps: Set<String>
        }
        let routes: [String: Fields]
        let upper_limits: [String: Double]
        let integer_fields: Set<String>
    }

    struct RecipeError: LocalizedError {
        let errorDescription: String?
        init(_ message: String) { errorDescription = message }
    }

    static func policy(in pipeline: URL?) throws -> Policy {
        guard let url = pipeline?.appendingPathComponent("mcp/schemas/portable-workflow-fields.json") else {
            throw RecipeError("The recipe policy is missing from this build.")
        }
        return try JSONDecoder().decode(Policy.self, from: Data(contentsOf: url))
    }

    static func export(_ workflow: SavedDesignWorkflow, named name: String, policy: Policy) throws -> Data {
        guard workflow.schema == 1 else { throw RecipeError("This workflow needs a newer Studio version.") }
        let parameters = try object(workflow.parameters)
        let options = try filtered(parameters, route: workflow.route, policy: policy)
        guard let required = policy.routes[workflow.route.rawValue]?.required, required.isSubset(of: options.keys) else {
            throw RecipeError("This workflow uses a method that the portable recipe cannot represent.")
        }
        return try JSONSerialization.data(withJSONObject: [
            "format": format, "schema": 1, "name": try title(name), "intention": workflow.intention.rawValue,
            "route": workflow.route.rawValue, "settings": options
        ], options: [.prettyPrinted, .sortedKeys])
    }

    static func read(_ data: Data, policy: Policy) throws -> SavedDesignWorkflow {
        let document = try object(data)
        guard Set(document.keys) == ["format", "schema", "name", "intention", "route", "settings"],
              document["format"] as? String == format, let version = document["schema"] as? NSNumber,
              !isBoolean(version), version.doubleValue == 1,
              let intention = DesignIntention(rawValue: document["intention"] as? String ?? ""),
              let route = DesignWorkflowRoute(rawValue: document["route"] as? String ?? ""),
              let name = document["name"] as? String,
              let options = document["settings"] as? [String: Any] else {
            throw RecipeError("Choose a version 1 iProteinStudio design recipe.")
        }
        let filteredOptions = try filtered(options, route: route, policy: policy)
        guard let required = policy.routes[route.rawValue]?.required, required.isSubset(of: options.keys),
              NSDictionary(dictionary: filteredOptions).isEqual(to: options) else {
            throw RecipeError("The recipe contains unsupported, private or out-of-range settings.")
        }
        let encoder = JSONEncoder()
        let defaults: Data
        switch route {
        case .rfd4: defaults = try encoder.encode(RFD4Request())
        case .rfd3: defaults = try encoder.encode(RFD3Request())
        case .proteinHunter, .rfd3Monomer: defaults = try encoder.encode(DesignRequest())
        case .nise: defaults = try encoder.encode(NISERequest())
        }
        var merged = try object(defaults)
        merged.merge(options) { base, incoming in
            if let old = base as? [String: Any], let new = incoming as? [String: Any] {
                return old.merging(new) { _, value in value }
            }
            return incoming
        }
        let parameters = try JSONSerialization.data(withJSONObject: merged)
        let decode = JSONDecoder()
        switch route {
        case .rfd4: _ = try decode.decode(RFD4Request.self, from: parameters)
        case .rfd3: _ = try decode.decode(RFD3Request.self, from: parameters)
        case .proteinHunter, .rfd3Monomer: _ = try decode.decode(DesignRequest.self, from: parameters)
        case .nise: _ = try decode.decode(NISERequest.self, from: parameters)
        }
        return SavedDesignWorkflow(name: try title(name), intention: intention, route: route, parameters: parameters)
    }

    private static func title(_ raw: String) throws -> String {
        let name = raw.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !name.isEmpty, name.utf8.count <= 120, name.rangeOfCharacter(from: .controlCharacters) == nil else {
            throw RecipeError("Choose a recipe name up to 120 bytes with no control characters.")
        }
        return name
    }

    private static func object(_ data: Data) throws -> [String: Any] {
        guard data.count <= maximumBytes,
              let object = try JSONSerialization.jsonObject(with: data) as? [String: Any] else {
            throw RecipeError("Expected a JSON recipe of at most 128 KiB.")
        }
        return object
    }

    private static func isBoolean(_ value: NSNumber) -> Bool { CFGetTypeID(value) == CFBooleanGetTypeID() }

    private static func boundedNumber(_ value: Any, upper: Double, integer: Bool = false) -> Bool {
        guard let number = value as? NSNumber, !isBoolean(number) else { return false }
        let numeric = number.doubleValue
        return (0...upper).contains(numeric) && (!integer || numeric.rounded() == numeric)
    }

    private static func filtered(_ input: [String: Any], route: DesignWorkflowRoute, policy: Policy) throws -> [String: Any] {
        guard let fields = policy.routes[route.rawValue] else { throw RecipeError("Unsupported recipe route.") }
        func valueFor(_ key: String, _ value: Any, scalar: Bool = false) -> Any? {
            if scalar && (boundedNumber(value, upper: 100_000) || (value as? NSNumber).map(isBoolean) == true) {
                return value
            } else if fields.numeric.contains(key) && boundedNumber(value, upper: policy.upper_limits[key] ?? 4_294_967_295,
                                                                      integer: policy.integer_fields.contains(key)) {
                return value
            } else if fields.switches.contains(key), let number = value as? NSNumber, isBoolean(number) {
                return value
            } else if let options = fields.options[key], let text = value as? String, options.contains(text) {
                return text
            } else if let options = fields.option_arrays[key], let values = value as? [String],
                      values.count <= 128, values.allSatisfy(options.contains) {
                return values
            } else if fields.numeric_arrays.contains(key), let list = value as? [Any], list.count <= 128,
                      list.allSatisfy({ boundedNumber($0, upper: 2000, integer: true) }) {
                return list
            } else if let options = fields.objects[key], let object = value as? [String: Any] {
                var subset: [String: Any] = [:]
                for (field, item) in object where options.contains(field) {
                    subset[field] = valueFor(key + "." + field, item, scalar: true)
                }
                return subset
            } else if fields.indexed_numeric_maps.contains(key), let object = value as? [String: Any],
                      object.count <= 2000, object.allSatisfy({ field, item in
                          guard let index = Int(field), String(index) == field, (1...2000).contains(index) else { return false }
                          return boundedNumber(item, upper: 10000, integer: true)
                      }) {
                return object
            }
            return nil
        }
        var result: [String: Any] = [:]
        for (key, value) in input { result[key] = valueFor(key, value) }
        return result
    }
}
