import tiktoken

enc1 = tiktoken.get_encoding("cl100k_base")
enc2 = tiktoken.encoding_for_model("gpt-4o")

#write message in german
tokens1 = enc1.encode("Hallo! Wie geht es dir?")
tokens2 = enc2.encode("Hello! How are you?")

print("Tokens from cl100k_base:", tokens1)
print("Tokens from gpt-4o:", tokens2)

original_text1 = enc1.decode(tokens1)
original_text2 = enc2.decode(tokens2)
print("\nDecoded text from cl100k_base:", original_text1)
print("Decoded text from gpt-4o:", original_text2)

#decode single token
for token in tokens1:
    #decoded_token = enc1.decode([token])
    decoded_token = enc1.decode_single_token_bytes(token)
    print(f"Decoded token {token} from cl100k_base: {decoded_token}")

#counting tokens
print("\nToken counts for token1:", len(tokens1))
print("Token counts for token2:", len(tokens2))