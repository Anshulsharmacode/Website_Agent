import argparse
from litellm import completion

DEFAULT_MODEL = "gemini/gemini-2.5-pro"

def main() -> None:
    parser = argparse.ArgumentParser(description="Call Gemini 2.5 via LiteLLM")
    parser.add_argument(
        "--prompt",
        default="Say hello from LiteLLM using Gemini 2.5.",
        help="Prompt to send to the model",
    )
    parser.add_argument(
        "--model",
        default=DEFAULT_MODEL,
        help="LiteLLM model name (example: gemini/gemini-2.5)",
    )
    args = parser.parse_args()

    response = completion(
        model=args.model,
        messages=[{"role": "user", "content": args.prompt}],
    )

    print(response.choices[0].message.content)


if __name__ == "__main__":
    main()
