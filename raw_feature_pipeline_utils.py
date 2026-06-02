class ContinuousOnlyHarmonizer:
    def __init__(self, continuous_features=None, eps=1e-8):
        self.continuous_features = list(continuous_features or [])
        self.eps = eps
        self.ref_mean = None
        self.ref_sd = None

    def fit(self, reference_df, features):
        self.features = list(features)
        self.continuous_features = [f for f in self.continuous_features if f in self.features]
        if self.continuous_features:
            x = reference_df[self.continuous_features].astype(float)
            self.ref_mean = x.mean(axis=0)
            self.ref_sd = x.std(axis=0, ddof=0).clip(lower=self.eps)
        return self

    def transform(self, df):
        out = df.copy()
        if not self.continuous_features:
            return out
        out.loc[:, self.continuous_features] = out[self.continuous_features].astype(float)
        x = out[self.continuous_features].astype(float)
        target_mean = x.mean(axis=0)
        target_sd = x.std(axis=0, ddof=0).clip(lower=self.eps)
        adjusted = (x - target_mean) / target_sd * self.ref_sd + self.ref_mean
        out.loc[:, self.continuous_features] = adjusted.to_numpy()
        return out
