import unittest

from decoy import Decoy

from agents_platform.clients.openai.protocol import OpenAiChat


class OpenAiChatProtocolTest(unittest.TestCase):
    def test_decoy_matches_protocol(self) -> None:
        decoy = Decoy()
        client = decoy.mock(cls=OpenAiChat)
        decoy.when(client.complete(messages=[], tools=[])).then_return(
            {"role": "assistant", "content": "ok"}
        )
        message = client.complete(messages=[], tools=[])
        self.assertEqual(message["content"], "ok")
        self.assertIsInstance(client, OpenAiChat)


if __name__ == "__main__":
    unittest.main()
