//! Tag format (SPEC.md section 5).
//!
//! The upper four bits of byte 2 select the format: 0 = old, 1 to 15 = new.
//!
//! | Byte | New format | Old format |
//! |---|---|---|
//! | 0 | material group, `A` to `Z` | material code, 1 to 50 |
//! | 1 | material number, 0 to 99 | colour code, 1 to 255 |
//! | 2 | version (upper), number of colours 0 to 4 (lower four bits) | 0 to 15 |
//! | 3 to 14 | four colours, three bytes each (R, G, B) | ignored |
//! | 15 | 0 to 127, meaning unknown | ignored |
//!
//! A wrong result is worse than none, so every value outside these limits makes
//! the whole tag unrecognized.

/// Bytes of a tag that count. Further bytes are ignored by the decoder.
pub const TAG_LEN: usize = 16;

/// Content of a recognized tag.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Tag {
    New {
        /// For example `QFA05`.
        material: String,
        /// 1 to 15.
        version: u8,
        /// Zero to four texts such as `FF8000`, upper case and without `#`.
        colors: Vec<String>,
    },
    /// Codes only. The tables belong to the host, so the adapter translates them.
    Old { material: u8, color: u8 },
}

/// Decodes a tag. Returns `None` for every tag that is not recognized; no input
/// causes a panic.
pub fn decode(data: &[u8]) -> Option<Tag> {
    // Fails for fewer than 16 bytes. The array type makes the constant indices
    // below provably valid.
    let tag: &[u8; TAG_LEN] = data.first_chunk()?;
    match tag[2] >> 4 {
        0 => decode_old(tag),
        version => decode_new(tag, version),
    }
}

/// Byte 2 is at most 15 here, because its upper four bits are 0.
fn decode_old(tag: &[u8; TAG_LEN]) -> Option<Tag> {
    let (material, color) = (tag[0], tag[1]);
    ((1..=50).contains(&material) && color >= 1).then_some(Tag::Old { material, color })
}

fn decode_new(tag: &[u8; TAG_LEN], version: u8) -> Option<Tag> {
    let (group, number, count) = (tag[0], tag[1], tag[2] & 0x0f);
    // Byte 15 is only limited, not checked: its rule is unknown (SPEC.md 7.5).
    if !group.is_ascii_uppercase() || number > 99 || count > 4 || tag[15] > 127 {
        return None;
    }
    Some(Tag::New {
        material: format!("QF{}{number:02}", char::from(group)),
        version,
        colors: tag[3..15]
            .chunks_exact(3)
            .take(usize::from(count))
            .map(|c| format!("{:02X}{:02X}{:02X}", c[0], c[1], c[2]))
            .collect(),
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn new_tag() -> [u8; 16] {
        [b'A', 5, 0x11, 255, 128, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
    }

    fn old_tag() -> [u8; 16] {
        let mut tag = [0; 16];
        tag[0] = 1;
        tag[1] = 1;
        tag
    }

    fn with(mut tag: [u8; 16], index: usize, value: u8) -> Option<Tag> {
        tag[index] = value;
        decode(&tag)
    }

    fn new_parts(tag: Option<Tag>) -> (String, u8, Vec<String>) {
        match tag {
            Some(Tag::New {
                material,
                version,
                colors,
            }) => (material, version, colors),
            other => panic!("expected a new tag, got {other:?}"),
        }
    }

    #[test]
    fn length_15_16_17() {
        assert_eq!(decode(&[]), None);
        assert_eq!(decode(&new_tag()[..15]), None);
        assert_eq!(decode(&old_tag()[..15]), None);
        let expected = decode(&new_tag());
        assert!(expected.is_some());
        let mut long = new_tag().to_vec();
        long.push(0xff);
        assert_eq!(decode(&long), expected);
    }

    #[test]
    fn new_group_limits() {
        assert_eq!(with(new_tag(), 0, b'A' - 1), None);
        assert_eq!(new_parts(with(new_tag(), 0, b'A')).0, "QFA05");
        assert_eq!(new_parts(with(new_tag(), 0, b'Z')).0, "QFZ05");
        assert_eq!(with(new_tag(), 0, b'Z' + 1), None);
        assert_eq!(with(new_tag(), 0, b'a'), None);
    }

    #[test]
    fn new_number_limits() {
        assert_eq!(new_parts(with(new_tag(), 1, 0)).0, "QFA00");
        assert_eq!(new_parts(with(new_tag(), 1, 99)).0, "QFA99");
        assert_eq!(with(new_tag(), 1, 100), None);
        assert_eq!(with(new_tag(), 1, 255), None);
    }

    #[test]
    fn version_limits_and_format_selection() {
        // Version 0 selects the old format: 'A' (65) is no valid old material,
        // and the same bytes with an old material code decode as old.
        assert_eq!(with(new_tag(), 2, 0x01), None);
        assert_eq!(new_parts(with(new_tag(), 2, 0x11)).1, 1);
        assert_eq!(new_parts(with(new_tag(), 2, 0xf1)).1, 15);
        assert_eq!(with(old_tag(), 2, 0x10), None);
    }

    #[test]
    fn color_count_limits() {
        let mut tag = new_tag();
        for (i, byte) in tag[3..15].iter_mut().enumerate() {
            *byte = i as u8 + 1;
        }
        let all = ["010203", "040506", "070809", "0A0B0C"];
        for count in 0..=4u8 {
            let colors = new_parts(with(tag, 2, 0x10 | count)).2;
            assert_eq!(colors, all[..usize::from(count)]);
        }
        for count in 5..=15u8 {
            assert_eq!(with(tag, 2, 0x10 | count), None);
        }
    }

    #[test]
    fn color_byte_limits() {
        let mut tag = new_tag();
        tag[3..6].copy_from_slice(&[0, 255, 0xab]);
        assert_eq!(new_parts(decode(&tag)).2, ["00FFAB"]);
    }

    #[test]
    fn new_byte_15_limits() {
        assert!(with(new_tag(), 15, 0).is_some());
        assert!(with(new_tag(), 15, 127).is_some());
        assert_eq!(with(new_tag(), 15, 128), None);
        assert_eq!(with(new_tag(), 15, 255), None);
    }

    #[test]
    fn old_material_limits() {
        assert_eq!(with(old_tag(), 0, 0), None);
        for material in [1, 50] {
            let expected = Tag::Old { material, color: 1 };
            assert_eq!(with(old_tag(), 0, material), Some(expected));
        }
        assert_eq!(with(old_tag(), 0, 51), None);
        assert_eq!(with(old_tag(), 0, 255), None);
    }

    #[test]
    fn old_color_limits() {
        assert_eq!(with(old_tag(), 1, 0), None);
        for color in [1, 255] {
            let expected = Tag::Old { material: 1, color };
            assert_eq!(with(old_tag(), 1, color), Some(expected));
        }
    }

    #[test]
    fn old_byte_2_limits_and_ignored_tail() {
        let expected = decode(&old_tag());
        assert_eq!(with(old_tag(), 2, 15), expected);
        assert_eq!(with(old_tag(), 2, 16), None);
        assert_eq!(with(old_tag(), 15, 255), expected);
    }

    /// Restates the rules of section 5 independently of the decoder's structure.
    fn is_valid(data: &[u8]) -> bool {
        data.len() >= 16
            && if data[2] < 16 {
                data[0] != 0 && data[0] < 51 && data[1] != 0
            } else {
                (65..91).contains(&data[0]) && data[1] < 100 && data[2] % 16 < 5 && data[15] < 128
            }
    }

    #[test]
    fn arbitrary_bytes_of_length_0_to_64_do_not_panic() {
        // xorshift64 with a fixed seed: reproducible and without a dependency.
        let mut state = 0x9e37_79b9_7f4a_7c15u64;
        let mut next = || {
            state ^= state << 13;
            state ^= state >> 7;
            state ^= state << 17;
            (state >> 32) as u8
        };
        let mut accepted = 0;
        for len in 0..=64 {
            for round in 0..20_000 {
                let mut data: Vec<u8> = (0..len).map(|_| next()).collect();
                // Purely random bytes are rarely valid; steer half of them.
                if round % 2 == 0 && len >= 3 {
                    data[0] = if round % 4 == 0 {
                        64 + data[0] % 28
                    } else {
                        data[0] % 52
                    };
                    data[1] %= 102;
                    data[2] &= if round % 4 == 0 { 0xf7 } else { 0x1f };
                }
                let result = decode(&data);
                assert_eq!(result.is_some(), is_valid(&data), "{data:?}");
                accepted += usize::from(result.is_some());
            }
            for fill in 0..=255 {
                let data = vec![fill; len];
                assert_eq!(decode(&data).is_some(), is_valid(&data), "{data:?}");
            }
        }
        assert!(accepted > 10_000, "only {accepted} valid samples");
    }

    #[test]
    fn all_values_of_the_first_three_bytes() {
        let mut tag = new_tag();
        for value in 0..1u32 << 24 {
            tag[..3].copy_from_slice(&value.to_le_bytes()[..3]);
            assert_eq!(decode(&tag).is_some(), is_valid(&tag), "{tag:?}");
        }
    }
}
