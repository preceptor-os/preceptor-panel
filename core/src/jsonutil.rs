use serde_json::{Map, Value};

use crate::error::{CoreError, Result};

pub fn require_object<'a>(data: &'a Value, label: &str) -> Result<&'a Map<String, Value>> {
    data.as_object()
        .ok_or_else(|| CoreError::schema(format!("{label} JSON root is not an object")))
}

pub fn require_object_items<'a>(
    items: Option<&'a Value>,
    label: &str,
) -> Result<Vec<&'a Map<String, Value>>> {
    let list = items
        .and_then(Value::as_array)
        .ok_or_else(|| CoreError::schema(format!("{label} is missing or not a list")))?;
    let mut objects = Vec::with_capacity(list.len());
    for (index, item) in list.iter().enumerate() {
        let obj = item.as_object().ok_or_else(|| {
            CoreError::schema(format!("{label}[{index}] is not an object"))
        })?;
        objects.push(obj);
    }
    Ok(objects)
}

pub fn str_field(map: &Map<String, Value>, key: &str) -> String {
    match map.get(key) {
        Some(Value::String(s)) => s.clone(),
        Some(Value::Null) | None => String::new(),
        Some(other) => other.to_string().trim_matches('"').to_string(),
    }
}

pub fn bool_field(map: &Map<String, Value>, key: &str) -> bool {
    matches!(map.get(key), Some(Value::Bool(true)))
}

pub fn u32_field(map: &Map<String, Value>, key: &str) -> u32 {
    map.get(key)
        .and_then(Value::as_u64)
        .and_then(|n| u32::try_from(n).ok())
        .unwrap_or(0)
}

pub fn parse_json_object(stdout: &str) -> Result<Value> {
    let text = stdout.trim();
    if text.is_empty() {
        return Err(CoreError::msg("empty stdout"));
    }
    let data: Value = serde_json::from_str(text)?;
    if !data.is_object() {
        return Err(CoreError::msg("JSON root is not an object"));
    }
    Ok(data)
}

pub fn parse_json_stream(stdout: &str) -> Result<Vec<Value>> {
    let text = stdout.trim();
    if text.is_empty() {
        return Err(CoreError::msg("empty stdout"));
    }
    let stream = serde_json::Deserializer::from_str(text).into_iter::<Value>();
    let mut out = Vec::new();
    for item in stream {
        let value = item?;
        if !value.is_object() {
            return Err(CoreError::msg("JSON stream item is not an object"));
        }
        out.push(value);
    }
    if out.is_empty() {
        return Err(CoreError::msg("JSON stream is empty"));
    }
    Ok(out)
}
