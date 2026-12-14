"""analysis.bot_model 单元测试：合成数据上的准确率与输出形状。"""
import unittest

from analysis import bot_model


class TestBotModel(unittest.TestCase):
    def test_accuracy_reasonable(self):
        X, y = bot_model.make_synthetic_dataset(2000, seed=0)
        X_tr, X_te, y_tr, y_te = bot_model.split_dataset(X, y, seed=0)
        model = bot_model.BotActionModel(seed=0).train(X_tr, y_tr)
        res = model.evaluate(X_te, y_te)
        self.assertGreater(res["accuracy"], 0.8)
        n = len(res["labels"])
        self.assertEqual(len(res["confusion_matrix"]), n)
        self.assertEqual(len(res["confusion_matrix"][0]), n)

    def test_predict_shape(self):
        X, y = bot_model.make_synthetic_dataset(200, seed=3)
        model = bot_model.BotActionModel(seed=3).train(X, y)
        pred = model.predict(X[:10])
        self.assertEqual(len(pred), 10)


if __name__ == "__main__":
    unittest.main()
