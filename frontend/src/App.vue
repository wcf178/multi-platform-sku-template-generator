<template>
  <div id="app">
    <el-container>
      <el-header class="header">
        <div>
          <h2>多平台 SKU 导入模板生成器</h2>
          <p>配置驱动 + 字段解析器 + 平台策略 + CSV/ZIP 输出</p>
        </div>
      </el-header>

      <el-main>
        <el-row :gutter="20">
          <el-col :span="8">
            <el-card shadow="hover">
              <div slot="header">演示流程</div>
              <el-steps direction="vertical" :active="4">
                <el-step title="读取 SKU 数据" description="使用脱敏 Hard SKU 示例数据"></el-step>
                <el-step title="选择平台" description="平台模板来自数据库配置"></el-step>
                <el-step title="解析字段" description="direct/static/mapping/custom"></el-step>
                <el-step title="生成文件" description="输出 CSV 并打包 ZIP"></el-step>
              </el-steps>
            </el-card>

            <el-card class="mt20" shadow="hover">
              <div slot="header">平台选择</div>
              <el-checkbox-group v-model="selectedPlatforms">
                <el-checkbox
                  v-for="platform in platforms"
                  :key="platform.platform_code"
                  :label="platform.platform_code"
                >
                  {{ platform.platform_code }} - {{ platform.name }}
                </el-checkbox>
              </el-checkbox-group>
              <el-button
                type="primary"
                class="mt20"
                :loading="generating"
                @click="handleGenerate"
              >
                生成模板
              </el-button>
            </el-card>
          </el-col>

          <el-col :span="16">
            <el-card shadow="hover">
              <div slot="header">SKU 数据预览</div>
              <el-table :data="skus" border size="small" height="280">
                <el-table-column prop="sku" label="SKU" width="190"></el-table-column>
                <el-table-column prop="spu" label="SPU" width="130"></el-table-column>
                <el-table-column prop="goodsName" label="商品名称" min-width="220"></el-table-column>
                <el-table-column prop="productLineName" label="产品线" width="120"></el-table-column>
                <el-table-column prop="goodsCost" label="成本" width="90"></el-table-column>
                <el-table-column prop="isFitting" label="配件" width="80"></el-table-column>
              </el-table>
            </el-card>

            <el-card class="mt20" shadow="hover">
              <div slot="header">生成结果</div>
              <el-empty v-if="!result" description="暂无生成结果"></el-empty>
              <div v-else>
                <el-alert
                  type="success"
                  :closable="false"
                  :title="`任务号：${result.job_no}`"
                ></el-alert>

                <div class="mt20" v-if="result.zip_file">
                  <el-button type="success" size="small">
                    <a :href="downloadUrl(result.zip_file.download_path)" target="_blank">
                      下载 ZIP：{{ result.zip_file.file_name }}
                    </a>
                  </el-button>
                </div>

                <el-table class="mt20" :data="result.files" border size="small">
                  <el-table-column prop="platform" label="平台" width="100"></el-table-column>
                  <el-table-column prop="file_name" label="文件名"></el-table-column>
                  <el-table-column label="下载" width="100">
                    <template slot-scope="scope">
                      <a :href="downloadUrl(scope.row.download_path)" target="_blank">下载</a>
                    </template>
                  </el-table-column>
                </el-table>

                <el-table
                  v-if="result.failures && result.failures.length"
                  class="mt20"
                  :data="result.failures"
                  border
                  size="small"
                >
                  <el-table-column prop="platform" label="失败平台" width="120"></el-table-column>
                  <el-table-column prop="error" label="失败原因"></el-table-column>
                </el-table>
              </div>
            </el-card>

            <el-card class="mt20" shadow="hover">
              <div slot="header">任务记录</div>
              <el-table :data="jobs" border size="small" height="220">
                <el-table-column prop="job_no" label="任务号" width="240"></el-table-column>
                <el-table-column prop="platforms" label="平台" width="130"></el-table-column>
                <el-table-column prop="sku_count" label="SKU数" width="80"></el-table-column>
                <el-table-column prop="success_count" label="成功" width="80"></el-table-column>
                <el-table-column prop="fail_count" label="失败" width="80"></el-table-column>
                <el-table-column prop="created_at" label="创建时间" width="170"></el-table-column>
              </el-table>
            </el-card>
          </el-col>
        </el-row>
      </el-main>
    </el-container>
  </div>
</template>

<script>
import {
  fetchJobs,
  fetchPlatforms,
  fetchSkus,
  generateTemplates,
  downloadUrl,
} from './api/client';

export default {
  name: 'App',
  data() {
    return {
      platforms: [],
      selectedPlatforms: [],
      skus: [],
      jobs: [],
      result: null,
      generating: false,
    };
  },
  mounted() {
    this.loadData();
  },
  methods: {
    downloadUrl,
    async loadData() {
      const [platformRes, skuRes, jobRes] = await Promise.all([
        fetchPlatforms(),
        fetchSkus(),
        fetchJobs(),
      ]);
      this.platforms = platformRes.data.data;
      this.selectedPlatforms = this.platforms.map(item => item.platform_code);
      this.skus = skuRes.data.data;
      this.jobs = jobRes.data.data;
    },
    async handleGenerate() {
      if (!this.selectedPlatforms.length) {
        this.$message.warning('请至少选择一个平台');
        return;
      }
      this.generating = true;
      try {
        const res = await generateTemplates(this.selectedPlatforms);
        this.result = res.data.data;
        await this.refreshJobs();
        this.$message.success('模板生成完成');
      } catch (error) {
        this.$message.error(error.response?.data?.detail || '模板生成失败');
      } finally {
        this.generating = false;
      }
    },
    async refreshJobs() {
      const jobRes = await fetchJobs();
      this.jobs = jobRes.data.data;
    },
  },
};
</script>

<style>
body {
  margin: 0;
  background: #f5f7fa;
}

a {
  color: inherit;
  text-decoration: none;
}

.header {
  height: 86px !important;
  padding: 14px 28px;
  color: #fff;
  background: #1f2d3d;
}

.header h2 {
  margin: 0 0 8px;
}

.header p {
  margin: 0;
  color: #d3dce6;
}

.mt20 {
  margin-top: 20px;
}
</style>
