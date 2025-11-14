module.exports = {
  devServer: {
    allowedHosts: 'all',
    client: {
      overlay: false, // Disable the error overlay completely
      logging: 'none', // Disable webpack logging
    },
  },
  webpack: {
    configure: (webpackConfig) => {
      // Suppress ResizeObserver warnings
      if (process.env.NODE_ENV === 'development') {
        webpackConfig.ignoreWarnings = [
          /ResizeObserver/,
        ];
        
        // Disable performance hints that might trigger warnings
        webpackConfig.performance = {
          hints: false,
        };
      }
      return webpackConfig;
    },
  },
};
