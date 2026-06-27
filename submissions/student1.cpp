#include <iostream>
#include <vector>
#include <algorithm>

using namespace std;

int solveKnapsack(int capacity, vector<int>& weights, vector<int>& values, int n) {
    vector<vector<int>> dp(n + 1, vector<int>(capacity + 1, 0));

    for (int i = 1; i <= n; i++) {
        for (int w = 1; w <= capacity; w++) {
            if (weights[i - 1] <= w) {
                dp[i][w] = max(values[i - 1] + dp[i - 1][w - weights[i - 1]], dp[i - 1][w]);
            } else {
                dp[i][w] = dp[i - 1][w];
            }
        }
    }
    return dp[n][capacity];
}

int main() {
    int n = 3;
    int capacity = 50;
    vector<int> values = {60, 100, 120};
    vector<int> weights = {10, 20, 30};
    
    cout << "Maximum value: " << solveKnapsack(capacity, weights, values, n) << endl;
    return 0;
}